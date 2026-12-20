from datetime import datetime

from sqlalchemy import DateTime, Integer, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ClassicPeriod(Base):
    """クラシック箱庭の開催（period）テーブル。"""

    __tablename__ = "classic_periods"
    __table_args__ = (
        UniqueConstraint("realm_id", "period_no", name="uq_classic_periods_realm_period"),
    )

    period_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    realm_id: Mapped[int] = mapped_column(Integer, nullable=False)
    period_no: Mapped[int] = mapped_column(Integer, nullable=False)
    global_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    next_turn_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    next_object_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
