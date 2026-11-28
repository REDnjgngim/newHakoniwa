from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db.session import get_db


def get_accessible_sector_id(sector_id: int) -> int:
    """アクセス可能なセクター ID を解決する（認証導入時にここで所有者検証を行う）。"""
    return sector_id


DbSession = Annotated[Session, Depends(get_db)]
AccessibleSectorId = Annotated[int, Depends(get_accessible_sector_id)]
