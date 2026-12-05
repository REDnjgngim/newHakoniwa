from typing import Annotated

from fastapi import Depends

from app.core.api.dependencies import DbSession
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.sectors.models import ClassicSector
from app.realms.classic.sectors.queries import get_sector_in_realm_or_raise


def get_classic_accessible_sector(
    sector_id: int,
    db: DbSession,
) -> ClassicSector:
    """セクターが対象 realm に属することを検証し、アクセス可能なセクターを返す。"""
    return get_sector_in_realm_or_raise(db, CLASSIC_REALM_ID, sector_id)


ClassicAccessibleSector = Annotated[ClassicSector, Depends(get_classic_accessible_sector)]
