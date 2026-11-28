from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Dialect,
    ForeignKey,
    Integer,
    String,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.realms.classic.masters import CommandType


class _CommandTypeColumn(TypeDecorator[CommandType]):
    """DB の文字列カラムと CommandType(StrEnum) を相互変換する型。"""

    impl = String(16)
    cache_ok = True

    def process_bind_param(self, value: CommandType | str | None, dialect: Dialect) -> str | None:
        if value is None:
            return None
        return CommandType(value).value

    def process_result_value(self, value: str | None, dialect: Dialect) -> CommandType | None:
        if value is None:
            return None
        return CommandType(value)


class ClassicTerrainMaster(Base):
    """クラシック箱庭の地形マスタ。"""

    __tablename__ = "classic_terrain_master"

    terrain_type: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)


class ClassicLayerMaster(Base):
    """クラシック箱庭のレイヤーマスタ。"""

    __tablename__ = "classic_layer_master"

    layer_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)


class ClassicCommandMaster(Base):
    """クラシック箱庭のコマンドマスタ。"""

    __tablename__ = "classic_command_master"

    command_code: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    command_type: Mapped[CommandType] = mapped_column(_CommandTypeColumn(), nullable=False)
    has_coordinate: Mapped[bool] = mapped_column(Boolean, nullable=False)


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
    terrain_grid: Mapped[list[list[dict[str, object]]]] = mapped_column(JSON, nullable=False)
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
    params: Mapped[dict[str, bool | int | float | str] | None] = mapped_column(JSON, nullable=True)
    summary_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estimated_turn: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_funds_delta: Mapped[int] = mapped_column(Integer, nullable=False)
