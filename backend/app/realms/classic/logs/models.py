from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ClassicLog(Base):
    """クラシック箱庭のフラットログテーブル。"""

    __tablename__ = "classic_logs"
    __table_args__ = (
        UniqueConstraint("sector_id", "global_turn", "seq", name="uq_classic_logs_sector_turn_seq"),
        Index("ix_classic_logs_sector_turn_type", "sector_id", "global_turn", "type"),
        Index("ix_classic_logs_sector_action", "sector_id", "action_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sector_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("classic_sectors.sector_id", ondelete="CASCADE"),
        nullable=False,
    )
    global_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    # Python 組み込み type および Base.metadata との衝突を避けつつ DB カラム名を仕様通り維持する
    event_type: Mapped[str] = mapped_column("type", String(64), nullable=False)
    action_id: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    visibility: Mapped[str] = mapped_column(String(16), nullable=False)
    event_metadata: Mapped[dict[str, object]] = mapped_column("metadata", JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
