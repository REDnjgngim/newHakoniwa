from fastapi import APIRouter, Depends

from app.core.api.dependencies import AccessibleSectorId, DbSession
from app.core.api.schemas import COMMON_ERROR_RESPONSES
from app.core.errors import NotFoundError
from app.realms.classic import service
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.schemas import (
    PeriodStateResponse,
    SaveCommandsRequest,
    SaveCommandsResponse,
    SectorMapResponse,
    SectorOverviewResponse,
)


def ensure_classic_realm(realm_id: int) -> None:
    """クラシック箱庭の realm ID であることを検証する。"""
    if realm_id != CLASSIC_REALM_ID:
        raise NotFoundError("指定された realm が見つかりません")


router = APIRouter(
    prefix="/api/realms/{realm_id}",
    tags=["classic"],
    dependencies=[Depends(ensure_classic_realm)],
    responses=COMMON_ERROR_RESPONSES,
)


@router.get(
    "/periods/{period_no}",
    response_model=PeriodStateResponse,
    response_model_exclude_none=True,
)
def get_period_state(
    realm_id: int,
    period_no: int,
    db: DbSession,
) -> PeriodStateResponse:
    """開催（period）の状態を返却する。"""
    return service.get_period_state(db, realm_id, period_no)


@router.get(
    "/sectors/{sector_id}",
    response_model=SectorOverviewResponse,
    response_model_exclude_none=True,
)
def get_sector_overview(
    sector_id: AccessibleSectorId,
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
    sector_id: AccessibleSectorId,
    db: DbSession,
) -> SectorMapResponse:
    """セクターのマップ本体を返却する。"""
    return service.get_sector_map(db, sector_id)


@router.put(
    "/sectors/{sector_id}/commands",
    response_model=SaveCommandsResponse,
    response_model_exclude_none=True,
)
def save_sector_commands(
    payload: SaveCommandsRequest,
    sector_id: AccessibleSectorId,
    db: DbSession,
) -> SaveCommandsResponse:
    """セクターの予約コマンドを一括保存する。"""
    saved = service.replace_commands(db, sector_id, payload.commands)
    return SaveCommandsResponse(commands=saved)
