from sqlalchemy import Boolean, Dialect, Integer, String, TypeDecorator, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base
from app.realms.classic.masters.definitions import CommandType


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
    cost: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
