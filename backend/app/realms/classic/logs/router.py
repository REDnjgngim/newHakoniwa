from typing import Annotated

from fastapi import APIRouter, Query

from app.core.api.dependencies import DbSession
from app.realms.classic.logs import service
from app.realms.classic.logs.schemas import SectorLogsResponse
from app.realms.classic.sectors.dependencies import ClassicAccessibleSector

router = APIRouter()


@router.get(
    "/sectors/{sector_id}/logs",
    response_model=SectorLogsResponse,
    response_model_exclude_none=True,
)
def get_sector_logs(
    sector: ClassicAccessibleSector,
    db: DbSession,
    global_turn: Annotated[int | None, Query(alias="globalTurn", ge=0)] = None,
    before_turn: Annotated[int | None, Query(alias="beforeTurn", ge=0)] = None,
    turn_limit: Annotated[int, Query(alias="turnLimit", ge=1, le=50)] = 1,
    after_turn: Annotated[int | None, Query(alias="afterTurn", ge=0)] = None,
    after_seq: Annotated[int | None, Query(alias="afterSeq", ge=0)] = None,
    event_type: Annotated[list[str] | None, Query(alias="eventType")] = None,
) -> SectorLogsResponse:
    """セクターのログをターン単位または増分モードで取得する。"""
    return service.get_sector_logs(
        db,
        sector,
        global_turn=global_turn,
        before_turn=before_turn,
        turn_limit=turn_limit,
        after_turn=after_turn,
        after_seq=after_seq,
        event_types=tuple(event_type) if event_type else (),
    )
