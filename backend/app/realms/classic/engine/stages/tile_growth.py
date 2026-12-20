from collections.abc import Sequence

from app.core.hex import GridBounds, OffsetCoord, get_neighbors
from app.realms.classic.config import (
    NATURAL_TOWN_SPAWN_PERMILLE,
    OIL_FIELD_DEPLETION_PERMILLE,
    OIL_FIELD_INCOME_FUNDS,
    PROBABILITY_DENOMINATOR,
    TOWN_ATTRACTED_CITY_GROWTH_MAX_UNITS,
    TOWN_ATTRACTED_CITY_GROWTH_MIN_UNITS,
    TOWN_ATTRACTED_GROWTH_MAX_UNITS,
    TOWN_ATTRACTED_GROWTH_MIN_UNITS,
    TOWN_CITY_THRESHOLD,
    TOWN_GROWTH_UNIT,
    TOWN_INITIAL_SCALE,
    TOWN_MAX_SCALE,
    TOWN_NORMAL_GROWTH_MAX_UNITS,
    TOWN_NORMAL_GROWTH_MIN_UNITS,
    TOWN_SHORTAGE_DELTA_MAX_UNITS,
    TOWN_SHORTAGE_DELTA_MIN_UNITS,
    WOODS_GROWTH_STEP,
    WOODS_MAX_SCALE,
)
from app.realms.classic.engine.state import ClassicWorldState, MapObjectState, SectorState
from app.realms.classic.logs.events import (
    ObjectChangeAction,
    ObjectChangeCause,
    ResourceChangeCause,
    ResourceType,
)
from app.realms.classic.logs.formatter import (
    emit_object_change,
    emit_resource_change,
)
from app.realms.classic.masters.definitions import ObjectType, TerrainType


def _grow_town(
    world: ClassicWorldState,
    sector: SectorState,
    coord: OffsetCoord,
    obj: MapObjectState,
    *,
    is_food_shortage: bool,
    is_attracted: bool,
) -> None:
    scale = obj.scale or 0
    if is_food_shortage:
        cause = ObjectChangeCause.FOOD_SHORTAGE
        delta = (
            world.rng.randint(TOWN_SHORTAGE_DELTA_MIN_UNITS, TOWN_SHORTAGE_DELTA_MAX_UNITS)
            * TOWN_GROWTH_UNIT
        )
    elif scale < TOWN_CITY_THRESHOLD:
        cause = (
            ObjectChangeCause.ATTRACTED_GROWTH if is_attracted else ObjectChangeCause.NATURAL_GROWTH
        )
        delta = (
            world.rng.randint(TOWN_ATTRACTED_GROWTH_MIN_UNITS, TOWN_ATTRACTED_GROWTH_MAX_UNITS)
            * TOWN_GROWTH_UNIT
            if is_attracted
            else world.rng.randint(TOWN_NORMAL_GROWTH_MIN_UNITS, TOWN_NORMAL_GROWTH_MAX_UNITS)
            * TOWN_GROWTH_UNIT
        )
    else:
        cause = (
            ObjectChangeCause.ATTRACTED_GROWTH if is_attracted else ObjectChangeCause.NATURAL_GROWTH
        )
        delta = (
            world.rng.randint(
                TOWN_ATTRACTED_CITY_GROWTH_MIN_UNITS,
                TOWN_ATTRACTED_CITY_GROWTH_MAX_UNITS,
            )
            * TOWN_GROWTH_UNIT
            if is_attracted
            else 0
        )

    new_scale = max(0, min(TOWN_MAX_SCALE, scale + delta))
    if new_scale == 0:
        removed = sector.remove_object(coord)
        target = removed if removed is not None else obj
        emit_object_change(
            world.events,
            sector_id=sector.sector_id,
            sector_name=sector.name,
            coord=coord,
            object_id=target.object_id,
            object_type=target.object_type,
            action=ObjectChangeAction.REMOVED,
            cause=cause,
            before_scale=scale,
            after_scale=0,
        )
    elif new_scale != scale:
        obj.scale = new_scale
        emit_object_change(
            world.events,
            sector_id=sector.sector_id,
            sector_name=sector.name,
            coord=coord,
            object_id=obj.object_id,
            object_type=obj.object_type,
            action=ObjectChangeAction.UPDATED,
            cause=cause,
            before_scale=scale,
            after_scale=new_scale,
        )


def _grow_woods(
    world: ClassicWorldState,
    sector: SectorState,
    coord: OffsetCoord,
    obj: MapObjectState,
) -> None:
    old_scale = obj.scale or 0
    new_scale = min(WOODS_MAX_SCALE, old_scale + WOODS_GROWTH_STEP)
    obj.scale = new_scale
    if new_scale != old_scale:
        emit_object_change(
            world.events,
            sector_id=sector.sector_id,
            sector_name=sector.name,
            coord=coord,
            object_id=obj.object_id,
            object_type=obj.object_type,
            action=ObjectChangeAction.UPDATED,
            cause=ObjectChangeCause.NATURAL_GROWTH,
            before_scale=old_scale,
            after_scale=new_scale,
        )


def _grow_oil_field(
    world: ClassicWorldState,
    sector: SectorState,
    coord: OffsetCoord,
    obj: MapObjectState,
) -> None:
    with world.events.action_scope():
        sector.funds += OIL_FIELD_INCOME_FUNDS
        emit_resource_change(
            world.events,
            sector_id=sector.sector_id,
            sector_name=sector.name,
            resource_type=ResourceType.FUNDS,
            delta=OIL_FIELD_INCOME_FUNDS,
            after_value=sector.funds,
            cause=ResourceChangeCause.OIL_FIELD_INCOME,
            coord=coord,
            object_id=obj.object_id,
            object_type=obj.object_type,
        )
        if world.rng.randint(1, PROBABILITY_DENOMINATOR) <= OIL_FIELD_DEPLETION_PERMILLE:
            removed = sector.remove_object(coord)
            target = removed if removed is not None else obj
            emit_object_change(
                world.events,
                sector_id=sector.sector_id,
                sector_name=sector.name,
                coord=coord,
                object_id=target.object_id,
                object_type=target.object_type,
                action=ObjectChangeAction.REMOVED,
                cause=ObjectChangeCause.DEPLETION,
            )


def _try_spawn_natural_town(
    world: ClassicWorldState,
    sector: SectorState,
    coord: OffsetCoord,
    bounds: GridBounds,
    initial_settlement_coords: set[OffsetCoord],
) -> None:
    if sector.get_terrain(coord).type != TerrainType.PLAINS:
        return
    neighbors = get_neighbors(coord, bounds)
    if (
        any(neighbor in initial_settlement_coords for neighbor in neighbors)
        and world.rng.randint(1, PROBABILITY_DENOMINATOR) <= NATURAL_TOWN_SPAWN_PERMILLE
    ):
        town = MapObjectState.create_surface(
            coord,
            ObjectType.TOWN,
            object_id=world.allocate_object_id(),
            scale=TOWN_INITIAL_SCALE,
        )
        sector.set_object(town)
        emit_object_change(
            world.events,
            sector_id=sector.sector_id,
            sector_name=sector.name,
            coord=coord,
            object_id=town.object_id,
            object_type=town.object_type,
            action=ObjectChangeAction.CREATED,
            cause=ObjectChangeCause.NATURAL_SPAWN,
            after_scale=TOWN_INITIAL_SCALE,
        )


def _grow_sector_tiles(world: ClassicWorldState, sector: SectorState) -> None:
    is_food_shortage = sector.food == 0
    is_attracted = sector.attraction_active_this_turn
    bounds = sector.grid_bounds()

    # 同一ターン内での自然村連鎖発生を防ぐため、開始時点の村・町・都市・農場座標を固定する
    initial_settlement_coords: set[OffsetCoord] = {
        OffsetCoord(x=obj.coord_x, y=obj.coord_y)
        for obj in sector.objects_by_coord.values()
        if obj.object_type in (ObjectType.TOWN, ObjectType.FARM)
    }

    coords = [
        OffsetCoord(x=x, y=y) for y in range(sector.map_height) for x in range(sector.map_width)
    ]
    world.rng.shuffle(coords)

    for coord in coords:
        obj = sector.get_object(coord)
        if obj is not None:
            if obj.object_type == ObjectType.TOWN:
                _grow_town(
                    world,
                    sector,
                    coord,
                    obj,
                    is_food_shortage=is_food_shortage,
                    is_attracted=is_attracted,
                )
            elif obj.object_type == ObjectType.WOODS:
                _grow_woods(world, sector, coord, obj)
            elif obj.object_type == ObjectType.OIL_FIELD:
                _grow_oil_field(world, sector, coord, obj)
            continue

        _try_spawn_natural_town(world, sector, coord, bounds, initial_settlement_coords)


def execute_tile_growth(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """単ヘックス成長処理（都市成長・自然村発生・森成長・海底油田収入/枯渇）。"""
    for sector_id in sector_ids:
        _grow_sector_tiles(world, world.sectors[sector_id])
