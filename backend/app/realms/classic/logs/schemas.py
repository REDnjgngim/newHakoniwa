from datetime import datetime

from app.core.api.schemas import CamelModel


class LogItemSchema(CamelModel):
    """ログ取得 API で返却する単一イベントログ。"""

    id: int
    sector_id: int
    global_turn: int
    seq: int
    type: str
    action_id: int
    text: str
    visibility: str
    metadata: dict[str, object]
    created_at: datetime


class SectorLogsResponse(CamelModel):
    """セクターログ取得 API のレスポンス。"""

    sector_id: int
    logs: list[LogItemSchema]
    has_more: bool
    next_before_turn: int | None = None
