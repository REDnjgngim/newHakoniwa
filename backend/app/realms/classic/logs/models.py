from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ClassicLog(Base):
    """クラシック箱庭のフラットログテーブル。"""

    __tablename__ = "classic_logs"
    __table_args__ = (
        Index("ix_classic_logs_sector_turn_type", "sector_id", "global_turn", "type"),
        Index("ix_classic_logs_sector_action", "sector_id", "action_id"),
    )

    sector_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("classic_sectors.sector_id", ondelete="CASCADE"),
        primary_key=True,
    )
    global_turn: Mapped[int] = mapped_column(Integer, primary_key=True)
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Python 組み込み type および Base.metadata との衝突を避けつつ DB カラム名を仕様通り維持する
    event_type: Mapped[str] = mapped_column("type", String(64), nullable=False)
    action_id: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    visibility: Mapped[str] = mapped_column(String(16), nullable=False)
    event_metadata: Mapped[dict[str, object]] = mapped_column("metadata", JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
