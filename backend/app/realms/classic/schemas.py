from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core.api.schemas import CamelModel


class PeriodStateResponse(CamelModel):
    """開催（period）の状態レスポンス。"""

    realm_id: int
    period_no: int
    global_turn: int
    next_turn_at: datetime


class CoordinateSchema(CamelModel):
    """マップ上のオフセット座標。"""

    x: int
    y: int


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


class ReservationCommandSchema(CamelModel):
    """予約コマンド項目。"""

    id: str
    command_code: str
    command_type: Literal["normal", "fast"]
    name: str
    coordinate: CoordinateSchema | None = None
    summary_text: str | None = None
    estimated_turn: int
    estimated_funds_delta: int
    # bool は int のサブクラスのため、先に bool を評価させて型が潰れるのを防ぐ
    params: dict[str, bool | int | float | str] | None = None


class SectorOverviewResponse(CamelModel):
    """セクターのステータスおよび予約コマンド一覧レスポンス。"""

    sector_id: int
    status: SectorStatusSchema
    commands: list[ReservationCommandSchema]


class SaveCommandsRequest(CamelModel):
    """予約コマンド一括保存リクエスト。"""

    commands: list[ReservationCommandSchema]


class SaveCommandsResponse(CamelModel):
    """予約コマンド一括保存レスポンス。"""

    commands: list[ReservationCommandSchema]
