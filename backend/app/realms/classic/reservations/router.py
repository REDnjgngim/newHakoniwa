from fastapi import APIRouter

from app.core.api.dependencies import AccessibleSectorId, DbSession
from app.realms.classic.reservations import service
from app.realms.classic.reservations.schemas import (
    SaveCommandsRequest,
    SaveCommandsResponse,
)

router = APIRouter()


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
