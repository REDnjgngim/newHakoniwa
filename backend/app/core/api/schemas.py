from typing import Any

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """入出力 JSON を camelCase に統一するための基底スキーマ。"""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class CoordinateSchema(CamelModel):
    """マップ上のオフセット座標。"""

    x: int
    y: int


class ErrorDetailSchema(CamelModel):
    """エラー詳細情報。"""

    code: str
    message: str
    details: dict[str, object] | list[object] | None = None


class ErrorResponseSchema(CamelModel):
    """全エンドポイント共通のエラーレスポンス。"""

    error: ErrorDetailSchema


COMMON_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponseSchema, "description": "リソースが見つかりません"},
    422: {"model": ErrorResponseSchema, "description": "バリデーションエラー"},
}
