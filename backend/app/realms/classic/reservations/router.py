from fastapi import APIRouter

from app.core.api.dependencies import DbTransactionSession
from app.realms.classic.reservations import service
from app.realms.classic.reservations.schemas import (
    SaveCommandsRequest,
    SaveCommandsResponse,
)
from app.realms.classic.sectors.dependencies import ClassicAccessibleSector

router = APIRouter()


@router.put(
    "/sectors/{sector_id}/commands",
    response_model=SaveCommandsResponse,
    response_model_exclude_none=True,
)
def save_sector_commands(
    payload: SaveCommandsRequest,
    sector: ClassicAccessibleSector,
    db: DbTransactionSession,
) -> SaveCommandsResponse:
    """セクターの予約コマンドを一括保存する。"""
    saved = service.replace_commands(db, sector, payload.commands)
    return SaveCommandsResponse(commands=saved)
