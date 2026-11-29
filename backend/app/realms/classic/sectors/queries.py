from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.sectors.models import ClassicSector


def get_sector_or_raise(db: Session, sector_id: int) -> ClassicSector:
    """セクターを取得し、存在しない場合は NotFoundError を送出する。"""
    sector = db.get(ClassicSector, sector_id)
    if sector is None:
        raise NotFoundError("指定されたセクターが見つかりません")
    return sector


def ensure_sector_in_realm(db: Session, realm_id: int, sector_id: int) -> None:
    """セクターが存在し、指定 realm に属する開催（period）配下にあることを検証する。"""
    matched_sector_id = db.scalar(
        select(ClassicSector.sector_id)
        .join(ClassicPeriod, ClassicSector.period_id == ClassicPeriod.period_id)
        .where(
            ClassicSector.sector_id == sector_id,
            ClassicPeriod.realm_id == realm_id,
        )
    )
    if matched_sector_id is None:
        raise NotFoundError("指定されたセクターが見つかりません")
