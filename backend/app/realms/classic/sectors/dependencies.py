from typing import Annotated

from fastapi import Depends

from app.core.api.dependencies import DbSession
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.sectors.queries import ensure_sector_in_realm


def get_classic_accessible_sector_id(
    sector_id: int,
    db: DbSession,
) -> int:
    """セクターが対象 realm に属することを検証し、アクセス可能なセクター ID を返す。"""
    ensure_sector_in_realm(db, CLASSIC_REALM_ID, sector_id)
    return sector_id


ClassicAccessibleSectorId = Annotated[int, Depends(get_classic_accessible_sector_id)]
