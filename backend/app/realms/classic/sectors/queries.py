from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.sectors.models import ClassicSector


def get_sector_or_raise(db: Session, sector_id: int) -> ClassicSector:
    """セクターを取得し、存在しない場合は NotFoundError を送出する。"""
    sector = db.get(ClassicSector, sector_id)
    if sector is None:
        raise NotFoundError("指定されたセクターが見つかりません")
    return sector
