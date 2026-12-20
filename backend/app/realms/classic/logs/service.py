from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.core.errors import DomainValidationError
from app.core.events import DefaultVisibilityPolicy, ViewerScope, VisibilityPolicy
from app.realms.classic.logs.queries import (
    list_logs_after,
    list_logs_by_turns,
    to_event_record,
)
from app.realms.classic.logs.schemas import LogItemSchema, SectorLogsResponse
from app.realms.classic.sectors.models import ClassicSector


def get_sector_logs(
    db: Session,
    sector: ClassicSector,
    *,
    global_turn: int | None = None,
    before_turn: int | None = None,
    turn_limit: int = 1,
    after_turn: int | None = None,
    after_seq: int | None = None,
    event_types: Sequence[str] = (),
    viewer_scope: ViewerScope = ViewerScope.OWNER,
    visibility_policy: VisibilityPolicy | None = None,
) -> SectorLogsResponse:
    """セクターのログをターン単位または増分モードで取得し、可視性ポリシーを適用して返す。"""
    if turn_limit < 1:
        raise DomainValidationError(
            code="INVALID_LOG_QUERY",
            message="turnLimit は 1 以上で指定してください。",
        )
    if (after_turn is None) != (after_seq is None):
        raise DomainValidationError(
            code="INVALID_LOG_QUERY",
            message="afterTurn と afterSeq は両方同時に指定してください。",
        )
    if after_turn is not None and (global_turn is not None or before_turn is not None):
        raise DomainValidationError(
            code="INVALID_LOG_QUERY",
            message="増分取得パラメータと globalTurn / beforeTurn は併用できません。",
        )
    if global_turn is not None and before_turn is not None:
        raise DomainValidationError(
            code="INVALID_LOG_QUERY",
            message="globalTurn と beforeTurn は併用できません。",
        )

    if after_turn is not None and after_seq is not None:
        rows = list_logs_after(
            db,
            sector_id=sector.sector_id,
            after_turn=after_turn,
            after_seq=after_seq,
            event_types=event_types,
        )
        has_more = False
        next_before_turn: int | None = None
    else:
        # 認証未実装の間は OWNER スコープ前提。
        # PUBLIC 閲覧を本格運用する際はクエリ側にも可視性条件を追加する。
        rows, has_more, next_before_turn = list_logs_by_turns(
            db,
            sector_id=sector.sector_id,
            global_turn=global_turn,
            before_turn=before_turn,
            turn_limit=turn_limit,
            event_types=event_types,
        )

    records = [to_event_record(row) for row in rows]
    policy = visibility_policy or DefaultVisibilityPolicy()
    filtered = policy.filter_records(records, viewer_scope)

    items: list[LogItemSchema] = []
    for record in filtered:
        if record.id is None:
            raise RuntimeError("永続化済みログの id が未採番です。")
        items.append(
            LogItemSchema(
                id=record.id,
                sector_id=record.sector_id,
                global_turn=record.global_turn,
                seq=record.seq,
                type=record.event_type,
                action_id=record.action_id,
                text=record.text,
                visibility=str(record.visibility),
                metadata=record.metadata,
                created_at=record.created_at,
            )
        )
    return SectorLogsResponse(
        sector_id=sector.sector_id,
        logs=items,
        has_more=has_more,
        next_before_turn=next_before_turn,
    )
