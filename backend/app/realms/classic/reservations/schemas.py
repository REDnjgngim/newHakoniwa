from pydantic import ConfigDict, Field

from app.core.api.schemas import CamelModel, CoordinateSchema
from app.realms.classic.masters.definitions import CommandType
from app.realms.classic.types import CommandParams

__all__ = [
    "CoordinateSchema",
    "ReservationCommandInput",
    "ReservationCommandSchema",
    "SaveCommandsRequest",
    "SaveCommandsResponse",
]


class ReservationCommandInput(CamelModel):
    """予約コマンドの入力項目。"""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(max_length=64)
    command_code: str = Field(max_length=64)
    coordinate: CoordinateSchema | None = None
    summary_text: str | None = Field(default=None, max_length=255)
    estimated_turn: int
    estimated_funds_delta: int
    params: CommandParams | None = None


class ReservationCommandSchema(ReservationCommandInput):
    """予約コマンドの出力項目（マスタ情報を補完済み）。"""

    command_type: CommandType
    name: str


class SaveCommandsRequest(CamelModel):
    """予約コマンド一括保存リクエスト。"""

    commands: list[ReservationCommandInput]


class SaveCommandsResponse(CamelModel):
    """予約コマンド一括保存レスポンス。"""

    commands: list[ReservationCommandSchema]
