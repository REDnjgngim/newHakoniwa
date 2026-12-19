from sqlalchemy import JSON, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.realms.classic.types import CommandParams


class ClassicCommandReservation(Base):
    """クラシック箱庭の予約コマンドテーブル。"""

    __tablename__ = "classic_command_reservations"
    __table_args__ = (
        UniqueConstraint(
            "sector_id",
            "command_uid",
            name="uq_classic_command_reservations_sector_uid",
        ),
    )

    sector_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("classic_sectors.sector_id"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    command_uid: Mapped[str] = mapped_column(String(64), nullable=False)
    command_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("classic_command_master.command_code"),
        nullable=False,
    )
    coord_x: Mapped[int | None] = mapped_column(Integer, nullable=True)
    coord_y: Mapped[int | None] = mapped_column(Integer, nullable=True)
    params: Mapped[CommandParams | None] = mapped_column(JSON, nullable=True)
    summary_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estimated_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_funds_delta: Mapped[int] = mapped_column(Integer, nullable=False)
