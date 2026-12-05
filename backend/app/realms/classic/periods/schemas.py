from datetime import datetime

from app.core.api.schemas import CamelModel


class PeriodStateResponse(CamelModel):
    """開催（period）の状態レスポンス。"""

    realm_id: int
    period_no: int
    global_turn: int
    next_turn_at: datetime
