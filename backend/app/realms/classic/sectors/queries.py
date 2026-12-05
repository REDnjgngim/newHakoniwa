from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.sectors.models import ClassicSector


def get_sector_in_realm_or_raise(db: Session, realm_id: int, sector_id: int) -> ClassicSector:
    """指定 realm に属する開催配下のセクターを 1 回の JOIN クエリで取得する。"""
    sector = db.scalar(
        select(ClassicSector)
        .join(ClassicPeriod, ClassicSector.period_id == ClassicPeriod.period_id)
        .where(
            ClassicSector.sector_id == sector_id,
            ClassicPeriod.realm_id == realm_id,
        )
    )
    if sector is None:
        raise NotFoundError("指定されたセクターが見つかりません")
    return sector
