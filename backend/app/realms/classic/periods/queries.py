from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.periods.models import ClassicPeriod


def find_period(db: Session, realm_id: int, period_no: int) -> ClassicPeriod | None:
    """指定された開催（period）を検索して返す。見つからない場合は None を返す。"""
    return db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == realm_id,
            ClassicPeriod.period_no == period_no,
        )
    )


def get_period_or_raise(db: Session, realm_id: int, period_no: int) -> ClassicPeriod:
    """指定された開催（period）を取得し、存在しない場合は NotFoundError を送出する。"""
    period = find_period(db, realm_id, period_no)
    if period is None:
        raise NotFoundError("指定された開催が見つかりません")
    return period
