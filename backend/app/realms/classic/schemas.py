from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, ConfigDict, Field

from app.core.api.schemas import CamelModel
from app.realms.classic.masters import CommandType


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


class ReservationCommandInput(CamelModel):
    """予約コマンドの入力項目。"""

    # 既存フロントからの余剰フィールド（name / commandType）を後方互換のため無視する
    model_config = ConfigDict(extra="ignore")

    id: str = Field(max_length=64)
    command_code: str = Field(max_length=64)
    coordinate: CoordinateSchema | None = None
    summary_text: str | None = Field(default=None, max_length=255)
    estimated_turn: int
    estimated_funds_delta: int
    # bool は int のサブクラスのため、先に bool を評価させて型が潰れるのを防ぐ
    params: dict[str, bool | int | float | str] | None = None


def _normalize_command_type(value: CommandType | str) -> CommandType:
    return CommandType(value)


class ReservationCommandSchema(ReservationCommandInput):
    """予約コマンドの出力項目（マスタ情報を補完済み）。"""

    # 既存テスト互換のため文字列リテラルも受け入れ、CommandType へ正規化する
    command_type: Annotated[
        CommandType | Literal["normal", "fast"],
        AfterValidator(_normalize_command_type),
    ]
    name: str


class SectorOverviewResponse(CamelModel):
    """セクターのステータスおよび予約コマンド一覧レスポンス。"""

    sector_id: int
    status: SectorStatusSchema
    commands: list[ReservationCommandSchema]


class SaveCommandsRequest(CamelModel):
    """予約コマンド一括保存リクエスト。"""

    commands: list[ReservationCommandInput]


class SaveCommandsResponse(CamelModel):
    """予約コマンド一括保存レスポンス。"""

    commands: list[ReservationCommandSchema]
