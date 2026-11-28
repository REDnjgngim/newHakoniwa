from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import DomainValidationError, NotFoundError
from app.realms.classic import terrain_store
from app.realms.classic.command_validation import validate_commands
from app.realms.classic.config import MAX_COMMAND_RESERVATIONS
from app.realms.classic.masters import CommandType
from app.realms.classic.models import (
    ClassicCommandMaster,
    ClassicCommandReservation,
    ClassicLayerMaster,
    ClassicPeriod,
    ClassicSector,
)
from app.realms.classic.schemas import (
    CoordinateSchema,
    LayerSchema,
    PeriodStateResponse,
    ReservationCommandInput,
    ReservationCommandSchema,
    SectorMapResponse,
    SectorOverviewResponse,
    SectorStatusSchema,
    TerrainCellSchema,
)


def _get_sector_or_raise(db: Session, sector_id: int) -> ClassicSector:
    sector = db.get(ClassicSector, sector_id)
    if sector is None:
        raise NotFoundError("指定されたセクターが見つかりません")
    return sector


def _load_command_masters(db: Session) -> dict[str, ClassicCommandMaster]:
    return {
        master.command_code: master for master in db.scalars(select(ClassicCommandMaster)).all()
    }


def _to_reservation_schema(
    row: ClassicCommandReservation,
    master: ClassicCommandMaster | None,
) -> ReservationCommandSchema:
    command_name = master.name if master is not None else row.command_code
    command_type = master.command_type if master is not None else CommandType.NORMAL
    coordinate = (
        CoordinateSchema(x=row.coord_x, y=row.coord_y)
        if row.coord_x is not None and row.coord_y is not None
        else None
    )
    return ReservationCommandSchema(
        id=row.command_uid,
        command_code=row.command_code,
        command_type=command_type,
        name=command_name,
        coordinate=coordinate,
        summary_text=row.summary_text,
        estimated_turn=row.estimated_turn,
        estimated_funds_delta=row.estimated_funds_delta,
        params=row.params,
    )


def get_period_state(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """指定された開催（period）の状態を取得する。"""
    period = db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == realm_id,
            ClassicPeriod.period_no == period_no,
        )
    )
    if period is None:
        raise NotFoundError("指定された開催が見つかりません")

    return PeriodStateResponse.model_validate(period)


def get_sector_overview(db: Session, sector_id: int) -> SectorOverviewResponse:
    """セクターのステータスと予約コマンド一覧を取得する。"""
    sector = _get_sector_or_raise(db, sector_id)

    reservations = db.scalars(
        select(ClassicCommandReservation)
        .where(ClassicCommandReservation.sector_id == sector_id)
        .order_by(ClassicCommandReservation.position.asc())
    ).all()
    command_masters = _load_command_masters(db)

    commands = [
        _to_reservation_schema(reservation, command_masters.get(reservation.command_code))
        for reservation in reservations
    ]

    return SectorOverviewResponse(
        sector_id=sector.sector_id,
        status=SectorStatusSchema.model_validate(sector),
        commands=commands,
    )


def get_sector_map(db: Session, sector_id: int) -> SectorMapResponse:
    """セクターのマップ本体を取得する。"""
    sector = _get_sector_or_raise(db, sector_id)

    raw_terrain = terrain_store.load_terrain(db, sector_id)
    if raw_terrain is None:
        raise NotFoundError("指定されたセクターの地形データが見つかりません")

    terrain_grid = [[TerrainCellSchema.model_validate(cell) for cell in row] for row in raw_terrain]

    layers = [
        LayerSchema(
            id=layer.layer_id,
            name=layer.name,
            order=layer.display_order,
            category=layer.category,
        )
        for layer in db.scalars(
            select(ClassicLayerMaster).order_by(ClassicLayerMaster.display_order.asc())
        ).all()
    ]

    return SectorMapResponse(
        sector_id=sector.sector_id,
        map_width=sector.map_width,
        map_height=sector.map_height,
        terrain_grid=terrain_grid,
        objects=[],
        units=[],
        layers=layers,
    )


def replace_commands(
    db: Session,
    sector_id: int,
    commands: Sequence[ReservationCommandInput],
) -> list[ReservationCommandSchema]:
    """セクターの予約コマンドを検証し、順序を保持して一括入れ替え保存する。"""
    sector = _get_sector_or_raise(db, sector_id)
    command_masters = _load_command_masters(db)
    command_has_coordinate = {
        code: master.has_coordinate for code, master in command_masters.items()
    }

    issue = validate_commands(
        commands=commands,
        command_has_coordinate=command_has_coordinate,
        map_width=sector.map_width,
        map_height=sector.map_height,
        max_commands=MAX_COMMAND_RESERVATIONS,
    )
    if issue is not None:
        raise DomainValidationError(
            code=issue.code,
            message=issue.message,
            index=issue.index,
        )

    db.execute(
        delete(ClassicCommandReservation).where(ClassicCommandReservation.sector_id == sector_id)
    )
    db.flush()

    saved_rows: list[ClassicCommandReservation] = []
    for index, command in enumerate(commands):
        row = ClassicCommandReservation(
            sector_id=sector_id,
            position=index,
            command_uid=command.id,
            command_code=command.command_code,
            coord_x=command.coordinate.x if command.coordinate is not None else None,
            coord_y=command.coordinate.y if command.coordinate is not None else None,
            params=command.params,
            summary_text=command.summary_text,
            estimated_turn=command.estimated_turn,
            estimated_funds_delta=command.estimated_funds_delta,
        )
        db.add(row)
        saved_rows.append(row)

    db.commit()
    return [
        _to_reservation_schema(row, command_masters.get(row.command_code)) for row in saved_rows
    ]
