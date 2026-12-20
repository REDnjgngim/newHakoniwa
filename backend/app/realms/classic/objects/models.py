from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.realms.classic.config import SURFACE_LAYER_ID


class ClassicMapObject(Base):
    """クラシック箱庭のマップ上オブジェクト（施設・資源等）テーブル。"""

    __tablename__ = "classic_map_objects"
    __table_args__ = (
        UniqueConstraint(
            "sector_id",
            "layer_id",
            "coord_x",
            "coord_y",
            name="uq_classic_map_objects_sector_layer_coord",
        ),
    )

    object_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    sector_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("classic_sectors.sector_id", ondelete="CASCADE"),
        nullable=False,
    )
    layer_id: Mapped[int] = mapped_column(Integer, nullable=False, default=SURFACE_LAYER_ID)
    coord_x: Mapped[int] = mapped_column(Integer, nullable=False)
    coord_y: Mapped[int] = mapped_column(Integer, nullable=False)
    object_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scale: Mapped[int | None] = mapped_column(Integer, nullable=True)
    level: Mapped[int | None] = mapped_column(Integer, nullable=True)
