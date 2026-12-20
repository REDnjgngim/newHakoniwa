from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.events import EventCollector, EventRecord, EventSubscriber, EventVisibility
from app.realms.classic.logs.models import ClassicLog


def to_event_record(row: ClassicLog) -> EventRecord:
    """ORM の ``ClassicLog`` 行を共通 ``EventRecord`` へ変換する。"""
    # SQLite は timezone=True 列を naive datetime として返すため UTC を補完する
    created_at = (
        row.created_at if row.created_at.tzinfo is not None else row.created_at.replace(tzinfo=UTC)
    )
    return EventRecord(
        id=row.id,
        sector_id=row.sector_id,
        global_turn=row.global_turn,
        seq=row.seq,
        event_type=row.event_type,
        action_id=row.action_id,
        text=row.text,
        metadata=dict(row.event_metadata),
        visibility=EventVisibility(row.visibility),
        created_at=created_at,
    )


def _to_orm_log(record: EventRecord) -> ClassicLog:
    return ClassicLog(
        sector_id=record.sector_id,
        global_turn=record.global_turn,
        seq=record.seq,
        event_type=record.event_type,
        action_id=record.action_id,
        text=record.text,
        visibility=str(record.visibility),
        event_metadata=dict(record.metadata),
        created_at=record.created_at,
    )


def get_max_seq_and_action_id_by_sector(
    db: Session,
    sector_ids: Sequence[int],
    global_turn: int,
) -> tuple[dict[int, int], dict[int, int]]:
    """指定ターンのセクター別最大 ``seq`` と最大 ``action_id`` を返す。"""
    unique_sector_ids = sorted(set(sector_ids))
    if not unique_sector_ids:
        return {}, {}

    rows = db.execute(
        select(
            ClassicLog.sector_id,
            func.max(ClassicLog.seq),
            func.max(ClassicLog.action_id),
        )
        .where(
            ClassicLog.sector_id.in_(unique_sector_ids),
            ClassicLog.global_turn == global_turn,
        )
        .group_by(ClassicLog.sector_id)
    ).all()

    max_seq_by_sector: dict[int, int] = {}
    max_action_id_by_sector: dict[int, int] = {}
    for sector_id, max_seq, max_action_id in rows:
        if max_seq is not None:
            max_seq_by_sector[sector_id] = int(max_seq)
        if max_action_id is not None:
            max_action_id_by_sector[sector_id] = int(max_action_id)
    return max_seq_by_sector, max_action_id_by_sector


def get_max_seq_by_sector(
    db: Session,
    sector_ids: Sequence[int],
    global_turn: int,
) -> dict[int, int]:
    """指定ターンのセクター別最大 ``seq`` を返す（未保存セクターは含まない）。"""
    max_seq_by_sector, _ = get_max_seq_and_action_id_by_sector(db, sector_ids, global_turn)
    return max_seq_by_sector


def save_turn_events(
    db: Session,
    *,
    global_turn: int,
    collector: EventCollector,
    created_at: datetime,
    subscribers: Sequence[EventSubscriber] = (),
) -> list[EventRecord]:
    """バッファに蓄積されたターンイベントをセクター別に連番採番して一括保存する。"""
    drafts = collector.drafts
    if not drafts:
        return []

    sector_ids = sorted({draft.sector_id for draft in drafts})
    initial_seq_by_sector, initial_action_id_by_sector = get_max_seq_and_action_id_by_sector(
        db, sector_ids, global_turn
    )
    records = collector.assign_sequences(
        global_turn=global_turn,
        created_at=created_at,
        initial_seq_by_sector=initial_seq_by_sector,
        initial_action_id_by_sector=initial_action_id_by_sector,
    )

    orm_rows = [_to_orm_log(record) for record in records]
    db.add_all(orm_rows)
    db.flush()

    persisted_records = [to_event_record(row) for row in orm_rows]
    for subscriber in subscribers:
        subscriber.handle_events(persisted_records)
    return persisted_records


def append_async_event(
    db: Session,
    *,
    sector_id: int,
    global_turn: int,
    event_type: str,
    text: str,
    metadata: Mapping[str, object] | None = None,
    visibility: EventVisibility = EventVisibility.PUBLIC,
    action_id: int | None = None,
    created_at: datetime | None = None,
    subscribers: Sequence[EventSubscriber] = (),
) -> EventRecord:
    """ターン外で発生した単発イベントを最大 ``seq + 1`` で即時保存する。"""
    resolved_created_at = created_at or datetime.now(UTC)
    if action_id is not None:
        max_seq_by_sector, _ = get_max_seq_and_action_id_by_sector(db, [sector_id], global_turn)
        orm_row = ClassicLog(
            sector_id=sector_id,
            global_turn=global_turn,
            seq=max_seq_by_sector.get(sector_id, 0) + 1,
            event_type=event_type,
            action_id=action_id,
            text=text,
            visibility=str(visibility),
            event_metadata=dict(metadata) if metadata is not None else {},
            created_at=resolved_created_at,
        )
        db.add(orm_row)
        db.flush()
        persisted = to_event_record(orm_row)
        for subscriber in subscribers:
            subscriber.handle_events([persisted])
        return persisted

    collector = EventCollector()
    collector.emit(
        sector_id=sector_id,
        event_type=event_type,
        text=text,
        metadata=metadata,
        visibility=visibility,
    )
    records = save_turn_events(
        db,
        global_turn=global_turn,
        collector=collector,
        created_at=resolved_created_at,
        subscribers=subscribers,
    )
    return records[0]


def list_logs_by_turns(
    db: Session,
    *,
    sector_id: int,
    global_turn: int | None = None,
    before_turn: int | None = None,
    turn_limit: int = 1,
    event_types: Sequence[str] = (),
) -> tuple[list[ClassicLog], bool, int | None]:
    """ターン単位でログを取得する（返却順は ``global_turn DESC, seq DESC``）。"""
    base_filters = [ClassicLog.sector_id == sector_id]
    if event_types:
        base_filters.append(ClassicLog.event_type.in_(event_types))

    if global_turn is not None:
        rows = list(
            db.scalars(
                select(ClassicLog)
                .where(*base_filters, ClassicLog.global_turn == global_turn)
                .order_by(ClassicLog.global_turn.desc(), ClassicLog.seq.desc())
            ).all()
        )
        older_turn = db.scalar(
            select(ClassicLog.global_turn)
            .where(*base_filters, ClassicLog.global_turn < global_turn)
            .limit(1)
        )
        has_more = older_turn is not None
        next_before_turn = global_turn if has_more else None
        return rows, has_more, next_before_turn

    turn_filters = list(base_filters)
    if before_turn is not None:
        turn_filters.append(ClassicLog.global_turn < before_turn)

    turns = list(
        db.scalars(
            select(ClassicLog.global_turn)
            .where(*turn_filters)
            .distinct()
            .order_by(ClassicLog.global_turn.desc())
            .limit(turn_limit + 1)
        ).all()
    )
    if not turns:
        return [], False, None

    has_more = len(turns) > turn_limit
    selected_turns = turns[:turn_limit]
    rows = list(
        db.scalars(
            select(ClassicLog)
            .where(*base_filters, ClassicLog.global_turn.in_(selected_turns))
            .order_by(ClassicLog.global_turn.desc(), ClassicLog.seq.desc())
        ).all()
    )
    next_before_turn = selected_turns[-1] if has_more else None
    return rows, has_more, next_before_turn


def list_logs_after(
    db: Session,
    *,
    sector_id: int,
    after_turn: int,
    after_seq: int,
    event_types: Sequence[str] = (),
) -> list[ClassicLog]:
    """指定位置より新しいログを ``(global_turn, seq)`` 昇順で取得する。"""
    filters = [
        ClassicLog.sector_id == sector_id,
        or_(
            ClassicLog.global_turn > after_turn,
            and_(ClassicLog.global_turn == after_turn, ClassicLog.seq > after_seq),
        ),
    ]
    if event_types:
        filters.append(ClassicLog.event_type.in_(event_types))

    return list(
        db.scalars(
            select(ClassicLog)
            .where(*filters)
            .order_by(ClassicLog.global_turn.asc(), ClassicLog.seq.asc())
        ).all()
    )
