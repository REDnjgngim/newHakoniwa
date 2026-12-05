from fastapi import APIRouter

from app.core.api.dependencies import DbSession
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.periods import service
from app.realms.classic.periods.schemas import PeriodStateResponse

router = APIRouter()


@router.get(
    "/periods/{period_no}",
    response_model=PeriodStateResponse,
    response_model_exclude_none=True,
)
def get_period_state(
    period_no: int,
    db: DbSession,
) -> PeriodStateResponse:
    """開催（period）の状態を返却する。"""
    return service.get_period_state(db, CLASSIC_REALM_ID, period_no)
