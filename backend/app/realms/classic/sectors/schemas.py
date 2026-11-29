from pydantic import Field

from app.core.api.schemas import CamelModel
from app.realms.classic.reservations.schemas import ReservationCommandSchema


class TerrainCellSchema(CamelModel):
    """地形セル情報。"""

    type: str
    has_impact_mark: bool | None = None


class LayerSchema(CamelModel):
    """レイヤー定義情報。"""

    id: int
    name: str
    order: int
    category: str | None = None


class SectorMapResponse(CamelModel):
    """セクターのマップ本体レスポンス。"""

    sector_id: int
    map_width: int
    map_height: int
    terrain_grid: list[list[TerrainCellSchema]]
    objects: list[dict[str, object]] = Field(default_factory=list)
    units: list[dict[str, object]] = Field(default_factory=list)
    layers: list[LayerSchema] | None = None


class SectorStatusSchema(CamelModel):
    """セクター固有ステータス。"""

    name: str | None = None
    rank: int
    population: int
    funds: int
    food: int
    area: int
    farm: int
    factory: int
    mine: int
    unemployed: int


class SectorOverviewResponse(CamelModel):
    """セクターのステータスおよび予約コマンド一覧レスポンス。"""

    sector_id: int
    status: SectorStatusSchema
    commands: list[ReservationCommandSchema]
