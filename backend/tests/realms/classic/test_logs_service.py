from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.events import EventCollector, EventRecord, EventVisibility, ViewerScope
from app.realms.classic.logs.models import ClassicLog
from app.realms.classic.logs.queries import (
    append_async_event,
    save_turn_events,
    to_event_record,
)
from app.realms.classic.logs.service import get_sector_logs
from app.realms.classic.sectors.models import ClassicSector


class _RecordingSubscriber:
    def __init__(self) -> None:
        self.received: list[EventRecord] = []

    def handle_events(self, events: Sequence[EventRecord]) -> None:
        self.received.extend(events)


class _DropByTypePolicy:
    def __init__(self, excluded_type: str) -> None:
        self._excluded_type = excluded_type

    def filter_records(
        self,
        records: Sequence[EventRecord],
        viewer_scope: ViewerScope,
    ) -> list[EventRecord]:
        del viewer_scope
        return [record for record in records if record.event_type != self._excluded_type]


def _add_second_sector(db: Session, sector_id: int = 2) -> ClassicSector:
    sector = ClassicSector(
        sector_id=sector_id,
        period_id=1,
        map_width=4,
        map_height=4,
        is_torus=False,
        terrain_grid=[[{"type": "plains"} for _ in range(4)] for _ in range(4)],
        name="第二の島",
        rank=2,
        population=0,
        funds=1000,
        food=10000,
        area=16,
        farm=0,
        factory=0,
        mine=0,
        unemployed=0,
    )
    db.add(sector)
    db.flush()
    return sector


def test_save_turn_events_assigns_per_sector_sequences_and_notifies_subscribers(
    seeded_db: Session,
) -> None:
    """複数セクターのイベントがセクター別 1 始まり連番で保存され購読者へ通知される。"""
    _add_second_sector(seeded_db, sector_id=2)
    collector = EventCollector()
    with collector.action_scope():
        collector.emit(
            sector_id=1,
            event_type="command_execute",
            text="島1-イベント1",
            metadata={"k": 1},
        )
        collector.emit(
            sector_id=1,
            event_type="terrain_change",
            text="島1-イベント2",
            metadata={"k": 1},
        )
    collector.emit(
        sector_id=2,
        event_type="object_change",
        text="島2-イベント1",
        metadata={"k": 2},
    )
    collector.emit(
        sector_id=1,
        event_type="resource_change",
        text="島1-イベント3",
        visibility=EventVisibility.SECRET,
    )

    subscriber = _RecordingSubscriber()
    created_at = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
    records = save_turn_events(
        seeded_db,
        global_turn=5,
        collector=collector,
        created_at=created_at,
        subscribers=[subscriber],
    )

    assert [(r.sector_id, r.global_turn, r.seq, r.action_id) for r in records] == [
        (1, 5, 1, 1),
        (1, 5, 2, 1),
        (2, 5, 1, 1),
        (1, 5, 3, 2),
    ]
    assert [r.id for r in records] == [1, 2, 3, 4]
    assert subscriber.received == records


def test_append_async_event_and_save_turn_events_keep_monotonic_seq(
    seeded_db: Session,
) -> None:
    """非同期単発保存とターン一括保存が同一ターンに混在しても seq と action_id が単調増加する。"""
    t0 = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
    first = append_async_event(
        seeded_db,
        sector_id=1,
        global_turn=10,
        event_type="async_notice",
        text="先行非同期イベント",
        created_at=t0,
    )
    assert first.seq == 1
    assert first.action_id == 1

    collector = EventCollector()
    collector.emit(sector_id=1, event_type="command_execute", text="ターン内イベント1")
    collector.emit(sector_id=1, event_type="object_change", text="ターン内イベント2")
    turn_records = save_turn_events(
        seeded_db,
        global_turn=10,
        collector=collector,
        created_at=t0,
    )
    assert [(r.seq, r.action_id) for r in turn_records] == [(2, 2), (3, 3)]
    assert [r.id for r in turn_records] == [2, 3]

    last = append_async_event(
        seeded_db,
        sector_id=1,
        global_turn=10,
        event_type="async_notice",
        text="後続非同期イベント",
        created_at=t0,
    )
    assert last.seq == 4
    assert last.action_id == 4
    assert last.id == 4

    linked = append_async_event(
        seeded_db,
        sector_id=1,
        global_turn=10,
        event_type="async_notice",
        text="既存アクション紐付け",
        action_id=2,
        created_at=t0,
    )
    assert linked.seq == 5
    assert linked.action_id == 2
    assert linked.id == 5


def test_get_sector_logs_applies_viewer_scope_and_custom_policy(
    seeded_db: Session,
) -> None:
    """PUBLIC スコープおよび差し替え VisibilityPolicy で非公開・対象外ログが除外される。"""
    sector = seeded_db.get(ClassicSector, 1)
    assert sector is not None

    t0 = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
    collector = EventCollector()
    collector.emit(
        sector_id=1,
        event_type="command_execute",
        text="公開イベント",
        visibility=EventVisibility.PUBLIC,
    )
    collector.emit(
        sector_id=1,
        event_type="resource_change",
        text="非公開収支イベント",
        visibility=EventVisibility.SECRET,
    )
    save_turn_events(seeded_db, global_turn=3, collector=collector, created_at=t0)

    owner_res = get_sector_logs(seeded_db, sector, viewer_scope=ViewerScope.OWNER)
    assert [log.text for log in owner_res.logs] == ["非公開収支イベント", "公開イベント"]

    public_res = get_sector_logs(seeded_db, sector, viewer_scope=ViewerScope.PUBLIC)
    assert [log.text for log in public_res.logs] == ["公開イベント"]

    custom_res = get_sector_logs(
        seeded_db,
        sector,
        viewer_scope=ViewerScope.OWNER,
        visibility_policy=_DropByTypePolicy("command_execute"),
    )
    assert [log.text for log in custom_res.logs] == ["非公開収支イベント"]


def test_to_event_record_normalizes_naive_datetime_to_utc() -> None:
    """SQLite 由来の naive datetime が UTC タイムゾーン付きに補完される。"""
    row = ClassicLog(
        id=42,
        sector_id=1,
        global_turn=1,
        seq=1,
        event_type="command_execute",
        action_id=1,
        text="テスト",
        visibility="public",
        event_metadata={"x": 1},
        created_at=datetime(2026, 12, 19, 9, 30, 0),
    )

    record = to_event_record(row)
    assert record.id == 42
    assert record.created_at.tzinfo == UTC
    assert record.created_at == datetime(2026, 12, 19, 9, 30, 0, tzinfo=UTC)
