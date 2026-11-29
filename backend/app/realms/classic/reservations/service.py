from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import DomainValidationError
from app.realms.classic.config import MAX_COMMAND_RESERVATIONS
from app.realms.classic.masters.definitions import CommandType
from app.realms.classic.masters.models import ClassicCommandMaster
from app.realms.classic.reservations.models import ClassicCommandReservation
from app.realms.classic.reservations.schemas import (
    CoordinateSchema,
    ReservationCommandInput,
    ReservationCommandSchema,
)
from app.realms.classic.reservations.validation import validate_commands
from app.realms.classic.sectors.queries import get_sector_or_raise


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


def list_reservation_commands(db: Session, sector_id: int) -> list[ReservationCommandSchema]:
    """セクターの予約コマンド一覧をマスタ情報付きで取得する。"""
    reservations = db.scalars(
        select(ClassicCommandReservation)
        .where(ClassicCommandReservation.sector_id == sector_id)
        .order_by(ClassicCommandReservation.position.asc())
    ).all()
    command_masters = _load_command_masters(db)

    return [
        _to_reservation_schema(reservation, command_masters.get(reservation.command_code))
        for reservation in reservations
    ]


def replace_commands(
    db: Session,
    sector_id: int,
    commands: Sequence[ReservationCommandInput],
) -> list[ReservationCommandSchema]:
    """セクターの予約コマンドを検証し、順序を保持して一括入れ替え保存する。"""
    sector = get_sector_or_raise(db, sector_id)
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
