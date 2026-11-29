from typing import Annotated, Literal

from pydantic import AfterValidator, ConfigDict, Field

from app.core.api.schemas import CamelModel
from app.realms.classic.masters.definitions import CommandType


class CoordinateSchema(CamelModel):
    """マップ上のオフセット座標。"""

    x: int
    y: int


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


class SaveCommandsRequest(CamelModel):
    """予約コマンド一括保存リクエスト。"""

    commands: list[ReservationCommandInput]


class SaveCommandsResponse(CamelModel):
    """予約コマンド一括保存レスポンス。"""

    commands: list[ReservationCommandSchema]
