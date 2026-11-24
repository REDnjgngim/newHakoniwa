from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.realms.classic import terrain_store
from app.realms.classic.command_validation import validate_commands
from app.realms.classic.config import MAX_COMMAND_RESERVATIONS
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
    ReservationCommandSchema,
    SectorMapResponse,
    SectorOverviewResponse,
    SectorStatusSchema,
    TerrainCellSchema,
)


class ResourceNotFoundError(Exception):
    """対象リソースが存在しない場合の例外。"""


class CommandValidationError(Exception):
    """予約コマンドのドメイン検証エラー例外。"""

    def __init__(self, code: str, message: str, index: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.index = index


def _to_command_type(raw_type: str) -> Literal["normal", "fast"]:
    return "fast" if raw_type == "fast" else "normal"


def get_period_state(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """指定された開催（period）の状態を取得する。"""
    period = db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == realm_id,
            ClassicPeriod.period_no == period_no,
        )
    )
    if period is None:
        raise ResourceNotFoundError("指定された開催が見つかりません")

    return PeriodStateResponse(
        realm_id=period.realm_id,
        period_no=period.period_no,
        global_turn=period.global_turn,
        next_turn_at=period.next_turn_at,
    )


def get_sector_overview(db: Session, sector_id: int) -> SectorOverviewResponse:
    """セクターのステータスと予約コマンド一覧を取得する。"""
    sector = db.get(ClassicSector, sector_id)
    if sector is None:
        raise ResourceNotFoundError("指定されたセクターが見つかりません")

    reservations = db.scalars(
        select(ClassicCommandReservation)
        .where(ClassicCommandReservation.sector_id == sector_id)
        .order_by(ClassicCommandReservation.position.asc())
    ).all()

    command_masters = {
        master.command_code: master for master in db.scalars(select(ClassicCommandMaster)).all()
    }

    commands: list[ReservationCommandSchema] = []
    for reservation in reservations:
        master = command_masters.get(reservation.command_code)
        command_name = master.name if master is not None else reservation.command_code
        command_type = _to_command_type(master.command_type) if master is not None else "normal"
        coordinate = (
            CoordinateSchema(x=reservation.coord_x, y=reservation.coord_y)
            if reservation.coord_x is not None and reservation.coord_y is not None
            else None
        )
        commands.append(
            ReservationCommandSchema(
                id=reservation.command_uid,
                command_code=reservation.command_code,
                command_type=command_type,
                name=command_name,
                coordinate=coordinate,
                summary_text=reservation.summary_text,
                estimated_turn=reservation.estimated_turn,
                estimated_funds_delta=reservation.estimated_funds_delta,
                params=reservation.params,
            )
        )

    status = SectorStatusSchema(
        name=sector.name,
        rank=sector.rank,
        population=sector.population,
        funds=sector.funds,
        food=sector.food,
        area=sector.area,
        farm=sector.farm,
        factory=sector.factory,
        mine=sector.mine,
        unemployed=sector.unemployed,
    )

    return SectorOverviewResponse(
        sector_id=sector.sector_id,
        status=status,
        commands=commands,
    )


def get_sector_map(db: Session, sector_id: int) -> SectorMapResponse:
    """セクターのマップ本体を取得する。"""
    sector = db.get(ClassicSector, sector_id)
    if sector is None:
        raise ResourceNotFoundError("指定されたセクターが見つかりません")

    raw_terrain = terrain_store.load_terrain(db, sector_id)
    if raw_terrain is None:
        raise ResourceNotFoundError("指定されたセクターの地形データが見つかりません")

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
    commands: list[ReservationCommandSchema],
) -> list[ReservationCommandSchema]:
    """セクターの予約コマンドを検証し、順序を保持して一括入れ替え保存する。"""
    sector = db.get(ClassicSector, sector_id)
    if sector is None:
        raise ResourceNotFoundError("指定されたセクターが見つかりません")

    command_masters = {
        master.command_code: master for master in db.scalars(select(ClassicCommandMaster)).all()
    }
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
        raise CommandValidationError(
            code=issue.code,
            message=issue.message,
            index=issue.index,
        )

    db.execute(
        delete(ClassicCommandReservation).where(ClassicCommandReservation.sector_id == sector_id)
    )
    db.flush()

    saved_commands: list[ReservationCommandSchema] = []
    for index, command in enumerate(commands):
        master = command_masters[command.command_code]
        coord_x = command.coordinate.x if command.coordinate is not None else None
        coord_y = command.coordinate.y if command.coordinate is not None else None
        db.add(
            ClassicCommandReservation(
                sector_id=sector_id,
                position=index,
                command_uid=command.id,
                command_code=command.command_code,
                coord_x=coord_x,
                coord_y=coord_y,
                params=command.params,
                summary_text=command.summary_text,
                estimated_turn=command.estimated_turn,
                estimated_funds_delta=command.estimated_funds_delta,
            )
        )
        saved_commands.append(
            ReservationCommandSchema(
                id=command.id,
                command_code=command.command_code,
                command_type=_to_command_type(master.command_type),
                name=master.name,
                coordinate=command.coordinate,
                summary_text=command.summary_text,
                estimated_turn=command.estimated_turn,
                estimated_funds_delta=command.estimated_funds_delta,
                params=command.params,
            )
        )

    db.commit()
    return saved_commands
