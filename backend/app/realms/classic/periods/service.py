from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.engine.runner import advance_period_turn
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.periods.schemas import PeriodStateResponse
from app.realms.classic.seed import reset_classic_period_to_seed


def get_period_state(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """指定された開催（period）の状態を取得する。"""
    period = db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == realm_id,
            ClassicPeriod.period_no == period_no,
        )
    )
    if period is None:
        raise NotFoundError("指定された開催が見つかりません")

    return PeriodStateResponse.model_validate(period)


def advance_turn(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """開発用: 指定された開催（period）のターンを 1 ターン進める。"""
    period = advance_period_turn(db, realm_id, period_no)
    return PeriodStateResponse.model_validate(period)


def debug_reset_period(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """デバッグ用: 指定された開催のセクター・オブジェクト・予約を初期シード状態へリセットする。"""
    period = reset_classic_period_to_seed(db, realm_id, period_no)
    return PeriodStateResponse.model_validate(period)
