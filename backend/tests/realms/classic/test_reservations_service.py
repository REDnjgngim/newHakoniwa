from sqlalchemy.orm import Session

from app.realms.classic.reservations import service
from app.realms.classic.reservations.schemas import CoordinateSchema, ReservationCommandInput
from app.realms.classic.sectors.models import ClassicSector


def test_replace_commands_flushes_without_committing_and_can_be_rolled_back(
    seeded_db: Session,
) -> None:
    """replace_commands 単体は commit せず rollback で取り消せることを確認する。"""
    sector = seeded_db.get(ClassicSector, 1)
    assert sector is not None

    initial_commands = [
        ReservationCommandInput(
            id="initial-cmd",
            command_code="RECRUIT",
            estimated_turn=1,
            estimated_funds_delta=-100,
        )
    ]
    service.replace_commands(seeded_db, sector, commands=initial_commands)
    seeded_db.commit()

    updated_commands = [
        ReservationCommandInput(
            id="uncommitted-cmd",
            command_code="LEVELING",
            coordinate=CoordinateSchema(x=1, y=2),
            estimated_turn=1,
            estimated_funds_delta=-100,
        )
    ]
    saved = service.replace_commands(seeded_db, sector, commands=updated_commands)
    assert [cmd.id for cmd in saved] == ["uncommitted-cmd"]
    assert [cmd.id for cmd in service.list_reservation_commands(seeded_db, 1)] == [
        "uncommitted-cmd"
    ]

    seeded_db.rollback()

    restored = service.list_reservation_commands(seeded_db, 1)
    assert [cmd.id for cmd in restored] == ["initial-cmd"]
