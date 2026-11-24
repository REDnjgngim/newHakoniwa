from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.api.dependencies import get_accessible_sector_id
from app.core.db.session import get_db
from app.realms.classic import service
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.schemas import (
    PeriodStateResponse,
    SaveCommandsRequest,
    SaveCommandsResponse,
    SectorMapResponse,
    SectorOverviewResponse,
)

router = APIRouter(prefix="/api/realms/{realm_id}", tags=["classic"])


def _ensure_classic_realm(realm_id: int) -> None:
    if realm_id != CLASSIC_REALM_ID:
        raise HTTPException(status_code=404, detail="指定された realm が見つかりません")


@router.get(
    "/periods/{period_no}",
    response_model=PeriodStateResponse,
    response_model_exclude_none=True,
)
def get_period_state(
    realm_id: int,
    period_no: int,
    db: Session = Depends(get_db),
) -> PeriodStateResponse:
    """開催（period）の状態を返却する。"""
    _ensure_classic_realm(realm_id)
    try:
        return service.get_period_state(db, realm_id, period_no)
    except service.ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/sectors/{sector_id}",
    response_model=SectorOverviewResponse,
    response_model_exclude_none=True,
)
def get_sector_overview(
    realm_id: int,
    sector_id: int = Depends(get_accessible_sector_id),
    db: Session = Depends(get_db),
) -> SectorOverviewResponse:
    """セクターのステータスおよび予約コマンド一覧を返却する。"""
    _ensure_classic_realm(realm_id)
    try:
        return service.get_sector_overview(db, sector_id)
    except service.ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/sectors/{sector_id}/map",
    response_model=SectorMapResponse,
    response_model_exclude_none=True,
)
def get_sector_map(
    realm_id: int,
    sector_id: int = Depends(get_accessible_sector_id),
    db: Session = Depends(get_db),
) -> SectorMapResponse:
    """セクターのマップ本体を返却する。"""
    _ensure_classic_realm(realm_id)
    try:
        return service.get_sector_map(db, sector_id)
    except service.ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put(
    "/sectors/{sector_id}/commands",
    response_model=SaveCommandsResponse,
    response_model_exclude_none=True,
)
def save_sector_commands(
    realm_id: int,
    payload: SaveCommandsRequest,
    sector_id: int = Depends(get_accessible_sector_id),
    db: Session = Depends(get_db),
) -> SaveCommandsResponse:
    """セクターの予約コマンドを一括保存する。"""
    _ensure_classic_realm(realm_id)
    try:
        saved = service.replace_commands(db, sector_id, payload.commands)
    except service.ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except service.CommandValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "code": exc.code,
                "message": exc.message,
                "index": exc.index,
            },
        ) from exc
    return SaveCommandsResponse(commands=saved)
