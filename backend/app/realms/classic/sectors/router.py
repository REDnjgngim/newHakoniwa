from fastapi import APIRouter

from app.core.api.dependencies import DbSession
from app.realms.classic.sectors import service
from app.realms.classic.sectors.dependencies import ClassicAccessibleSectorId
from app.realms.classic.sectors.schemas import (
    SectorMapResponse,
    SectorOverviewResponse,
)

router = APIRouter()


@router.get(
    "/sectors/{sector_id}",
    response_model=SectorOverviewResponse,
    response_model_exclude_none=True,
)
def get_sector_overview(
    sector_id: ClassicAccessibleSectorId,
    db: DbSession,
) -> SectorOverviewResponse:
    """セクターのステータスおよび予約コマンド一覧を返却する。"""
    return service.get_sector_overview(db, sector_id)


@router.get(
    "/sectors/{sector_id}/map",
    response_model=SectorMapResponse,
    response_model_exclude_none=True,
)
def get_sector_map(
    sector_id: ClassicAccessibleSectorId,
    db: DbSession,
) -> SectorMapResponse:
    """セクターのマップ本体を返却する。"""
    return service.get_sector_map(db, sector_id)
