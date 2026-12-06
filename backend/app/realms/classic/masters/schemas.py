from app.core.api.schemas import CamelModel
from app.realms.classic.masters.definitions import CommandType


class TerrainMasterSchema(CamelModel):
    """地形マスタレスポンス項目。"""

    terrain_type: str
    name: str


class LayerMasterSchema(CamelModel):
    """レイヤーマスタレスポンス項目。"""

    id: int
    name: str
    order: int
    category: str


class CommandMasterSchema(CamelModel):
    """コマンドマスタレスポンス項目。"""

    command_code: str
    name: str
    command_type: CommandType
    has_coordinate: bool
    cost: int


class ClassicMastersResponse(CamelModel):
    """クラシック箱庭のマスタ一覧レスポンス。"""

    terrains: list[TerrainMasterSchema]
    layers: list[LayerMasterSchema]
    commands: list[CommandMasterSchema]
