from app.core.api.schemas import CamelModel
from app.realms.classic.masters.cache import CachedLayerMaster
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

    @classmethod
    def from_cached(cls, layer: CachedLayerMaster) -> "LayerMasterSchema":
        """キャッシュ済みレイヤーマスタから API レスポンス用スキーマを生成する。"""
        return cls(
            id=layer.layer_id,
            name=layer.name,
            order=layer.display_order,
            category=layer.category,
        )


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
