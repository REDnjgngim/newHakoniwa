import random
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, undefer

from app.core.engine import run_turn_cycle
from app.core.events import EventSubscriber
from app.realms.classic.config import SURFACE_LAYER_ID
from app.realms.classic.engine.stages import build_classic_turn_pipeline
from app.realms.classic.engine.state import (
    ClassicWorldState,
    MapObjectState,
    ReservationState,
    SectorState,
    TerrainCellState,
)
from app.realms.classic.logs.queries import save_turn_events
from app.realms.classic.masters.cache import get_masters_snapshot
from app.realms.classic.objects.models import ClassicMapObject
from app.realms.classic.objects.queries import list_sectors_map_objects
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.periods.queries import get_period_or_raise
from app.realms.classic.reservations.models import ClassicCommandReservation
from app.realms.classic.sectors.models import ClassicSector


def _to_terrain_grid_state(raw_grid: list[list[dict[str, object]]]) -> list[list[TerrainCellState]]:
    return [
        [
            TerrainCellState(
                type=str(cell["type"]),
                has_impact_mark=bool(
                    cell.get("has_impact_mark") or cell.get("hasImpactMark") or False
                ),
            )
            for cell in row
        ]
        for row in raw_grid
    ]


def _serialize_terrain_grid(grid: list[list[TerrainCellState]]) -> list[list[dict[str, object]]]:
    return [
        [
            {"type": cell.type, "has_impact_mark": True}
            if cell.has_impact_mark
            else {"type": cell.type}
            for cell in row
        ]
        for row in grid
    ]


def _load_turn_world_state(
    db: Session,
    period: ClassicPeriod,
    *,
    rng: random.Random | None,
    now: datetime | None,
) -> tuple[ClassicWorldState, list[ClassicSector], dict[int, dict[int, ClassicMapObject]]]:
    sector_rows = list(
        db.scalars(
            select(ClassicSector)
            .options(undefer(ClassicSector.terrain_grid))
            .where(ClassicSector.period_id == period.period_id)
            .order_by(ClassicSector.sector_id.asc())
        ).all()
    )
    sector_ids = [row.sector_id for row in sector_rows]

    object_rows = list_sectors_map_objects(db, sector_ids)
    reservation_rows = (
        list(
            db.scalars(
                select(ClassicCommandReservation)
                .where(ClassicCommandReservation.sector_id.in_(sector_ids))
                .order_by(
                    ClassicCommandReservation.sector_id.asc(),
                    ClassicCommandReservation.position.asc(),
                )
            ).all()
        )
        if sector_ids
        else []
    )

    initial_surface_objects: dict[int, dict[int, ClassicMapObject]] = defaultdict(dict)
    objects_by_sector: dict[int, dict[tuple[int, int], MapObjectState]] = defaultdict(dict)
    for obj in object_rows:
        if obj.layer_id != SURFACE_LAYER_ID:
            continue
        initial_surface_objects[obj.sector_id][obj.object_id] = obj
        objects_by_sector[obj.sector_id][(obj.coord_x, obj.coord_y)] = MapObjectState(
            object_id=obj.object_id,
            layer_id=obj.layer_id,
            coord_x=obj.coord_x,
            coord_y=obj.coord_y,
            object_type=obj.object_type,
            scale=obj.scale,
            level=obj.level,
        )

    reservations_by_sector: dict[int, list[ReservationState]] = defaultdict(list)
    for res in reservation_rows:
        reservations_by_sector[res.sector_id].append(
            ReservationState(
                command_uid=res.command_uid,
                command_code=res.command_code,
                coord_x=res.coord_x,
                coord_y=res.coord_y,
                params=dict(res.params) if res.params is not None else None,
                summary_text=res.summary_text,
                estimated_turn=res.estimated_turn,
                estimated_funds_delta=res.estimated_funds_delta,
            )
        )

    sectors_by_id: dict[int, SectorState] = {
        row.sector_id: SectorState(
            sector_id=row.sector_id,
            name=row.name or "",
            map_width=row.map_width,
            map_height=row.map_height,
            is_torus=row.is_torus,
            rank=row.rank,
            population=row.population,
            funds=row.funds,
            food=row.food,
            area=row.area,
            farm=row.farm,
            factory=row.factory,
            mine=row.mine,
            unemployed=row.unemployed,
            terrain_grid=_to_terrain_grid_state(row.terrain_grid),
            objects_by_coord=objects_by_sector[row.sector_id],
            reservations=reservations_by_sector[row.sector_id],
        )
        for row in sector_rows
    }

    max_db_object_id = db.scalar(select(func.max(ClassicMapObject.object_id))) or 0
    next_object_id = max(period.next_object_id, max_db_object_id + 1)
    masters_snapshot = get_masters_snapshot(db)
    world = ClassicWorldState(
        global_turn=period.global_turn,
        next_turn_at=period.next_turn_at,
        now=now or datetime.now(UTC),
        sectors=sectors_by_id,
        command_masters=masters_snapshot.commands_by_code,
        rng=rng or random.Random(),
        next_object_id=next_object_id,
    )
    return world, sector_rows, initial_surface_objects


def _sync_surface_objects(
    db: Session,
    sector_rows: list[ClassicSector],
    world: ClassicWorldState,
    initial_surface_objects: dict[int, dict[int, ClassicMapObject]],
) -> None:
    # ユニーク制約衝突を防ぐため、削除対象の地表オブジェクトを先に一括削除・flush する
    deleted_objects: list[ClassicMapObject] = []
    for sector_row in sector_rows:
        state = world.sectors[sector_row.sector_id]
        initial_by_id = initial_surface_objects[sector_row.sector_id]
        final_ids = {obj.object_id for obj in state.objects_by_coord.values()}
        for obj_id, orm_obj in initial_by_id.items():
            if obj_id not in final_ids:
                deleted_objects.append(orm_obj)

    if deleted_objects:
        for orm_obj in deleted_objects:
            db.delete(orm_obj)
        db.flush()

    for sector_row in sector_rows:
        state = world.sectors[sector_row.sector_id]
        initial_by_id = initial_surface_objects[sector_row.sector_id]
        for obj_state in state.objects_by_coord.values():
            existing = initial_by_id.get(obj_state.object_id)
            if existing is not None:
                existing.layer_id = obj_state.layer_id
                existing.coord_x = obj_state.coord_x
                existing.coord_y = obj_state.coord_y
                existing.object_type = obj_state.object_type
                existing.scale = obj_state.scale
                existing.level = obj_state.level
            else:
                db.add(
                    ClassicMapObject(
                        object_id=obj_state.object_id,
                        sector_id=sector_row.sector_id,
                        layer_id=obj_state.layer_id,
                        coord_x=obj_state.coord_x,
                        coord_y=obj_state.coord_y,
                        object_type=obj_state.object_type,
                        scale=obj_state.scale,
                        level=obj_state.level,
                    )
                )


def _replace_sector_reservations(
    db: Session,
    sector_ids: list[int],
    world: ClassicWorldState,
) -> None:
    if not sector_ids:
        return

    db.execute(
        delete(ClassicCommandReservation).where(ClassicCommandReservation.sector_id.in_(sector_ids))
    )
    db.flush()

    for sector_id in sector_ids:
        state = world.sectors[sector_id]
        for position, res in enumerate(state.reservations):
            db.add(
                ClassicCommandReservation(
                    sector_id=sector_id,
                    position=position,
                    command_uid=res.command_uid,
                    command_code=res.command_code,
                    coord_x=res.coord_x,
                    coord_y=res.coord_y,
                    params=res.params if res.params else None,
                    summary_text=res.summary_text,
                    estimated_turn=res.estimated_turn,
                    estimated_funds_delta=res.estimated_funds_delta,
                )
            )


def _persist_turn_result(
    db: Session,
    period: ClassicPeriod,
    sector_rows: list[ClassicSector],
    world: ClassicWorldState,
    initial_surface_objects: dict[int, dict[int, ClassicMapObject]],
    event_subscribers: Sequence[EventSubscriber] = (),
) -> None:
    period.global_turn = world.global_turn
    period.next_turn_at = world.next_turn_at
    period.next_object_id = world.next_object_id

    _sync_surface_objects(db, sector_rows, world, initial_surface_objects)

    for sector_row in sector_rows:
        state = world.sectors[sector_row.sector_id]
        sector_row.rank = state.rank
        sector_row.population = state.population
        sector_row.funds = state.funds
        sector_row.food = state.food
        sector_row.area = state.area
        sector_row.farm = state.farm
        sector_row.factory = state.factory
        sector_row.mine = state.mine
        sector_row.unemployed = state.unemployed
        sector_row.terrain_grid = _serialize_terrain_grid(state.terrain_grid)

    sector_ids = [row.sector_id for row in sector_rows]
    _replace_sector_reservations(db, sector_ids, world)
    save_turn_events(
        db,
        global_turn=world.global_turn,
        collector=world.events,
        created_at=world.now,
        subscribers=event_subscribers,
    )
    db.flush()


def advance_period_turn(
    db: Session,
    realm_id: int,
    period_no: int,
    *,
    rng: random.Random | None = None,
    now: datetime | None = None,
    event_subscribers: Sequence[EventSubscriber] = (),
) -> ClassicPeriod:
    """指定開催の全セクターを対象にターン処理を 1 回実行し、DB へ flush する。"""
    period = get_period_or_raise(db, realm_id, period_no)
    world, sector_rows, initial_surface_objects = _load_turn_world_state(
        db,
        period,
        rng=rng,
        now=now,
    )
    sector_ids = [row.sector_id for row in sector_rows]

    pipeline = build_classic_turn_pipeline()
    run_turn_cycle(pipeline, world, sector_ids)

    _persist_turn_result(
        db,
        period,
        sector_rows,
        world,
        initial_surface_objects,
        event_subscribers=event_subscribers,
    )
    return period
