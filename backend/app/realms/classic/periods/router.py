from fastapi import APIRouter

from app.core.api.dependencies import DbSession, DbTransactionSession
from app.core.api.schemas import COMMON_ERROR_RESPONSES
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


@router.post(
    "/periods/{period_no}/advance-turn",
    response_model=PeriodStateResponse,
    response_model_exclude_none=True,
    responses=COMMON_ERROR_RESPONSES,
    summary="開発用ターン進行",
)
def advance_period_turn(
    period_no: int,
    db: DbTransactionSession,
) -> PeriodStateResponse:
    """開発用: 指定された開催（period）のターンを 1 ターン進める。"""
    return service.advance_turn(db, CLASSIC_REALM_ID, period_no)
