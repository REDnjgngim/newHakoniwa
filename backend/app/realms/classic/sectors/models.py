from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class ClassicSector(Base):
    """クラシック箱庭のセクター（島）テーブル。"""

    __tablename__ = "classic_sectors"

    sector_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    period_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("classic_periods.period_id"),
        nullable=False,
    )
    map_width: Mapped[int] = mapped_column(Integer, nullable=False)
    map_height: Mapped[int] = mapped_column(Integer, nullable=False)
    is_torus: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    terrain_grid: Mapped[list[list[dict[str, object]]]] = mapped_column(
        JSON, nullable=False, deferred=True
    )
    name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    population: Mapped[int] = mapped_column(Integer, nullable=False)
    funds: Mapped[int] = mapped_column(Integer, nullable=False)
    food: Mapped[int] = mapped_column(Integer, nullable=False)
    area: Mapped[int] = mapped_column(Integer, nullable=False)
    farm: Mapped[int] = mapped_column(Integer, nullable=False)
    factory: Mapped[int] = mapped_column(Integer, nullable=False)
    mine: Mapped[int] = mapped_column(Integer, nullable=False)
    unemployed: Mapped[int] = mapped_column(Integer, nullable=False)
