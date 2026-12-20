"""core.events の単体テスト。"""

import ast
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.events import (
    DefaultVisibilityPolicy,
    EventCollector,
    EventDraft,
    EventRecord,
    EventSubscriber,
    EventVisibility,
    ViewerScope,
    VisibilityPolicy,
)


def test_enums_values() -> None:
    """EventVisibility と ViewerScope の文字列表現を確認する。"""
    assert EventVisibility.PUBLIC == "public"
    assert EventVisibility.SECRET == "secret"
    assert ViewerScope.OWNER == "owner"
    assert ViewerScope.PUBLIC == "public"


def test_emit_uses_default_and_injected_action_id_factory() -> None:
    """デフォルト連番生成器と注入生成器で int の action_id が発行されることを確認する。"""
    default_collector = EventCollector()
    first = default_collector.emit(sector_id=1, event_type="sample", text="1件目")
    second = default_collector.emit(sector_id=1, event_type="sample", text="2件目")

    assert first.action_id == 1
    assert second.action_id == 2
    assert first.visibility == EventVisibility.PUBLIC
    assert first.metadata == {}

    counter = 100

    def _factory() -> int:
        nonlocal counter
        counter += 1
        return counter

    deterministic_collector = EventCollector(action_id_factory=_factory)
    d1 = deterministic_collector.emit(sector_id=1, event_type="sample", text="A")
    d2 = deterministic_collector.emit(
        sector_id=1,
        event_type="sample",
        text="B",
        action_id=999,
    )
    assert d1.action_id == 101
    assert d2.action_id == 999
    assert counter == 101


def test_action_scope_nesting_explicit_override_and_exception_cleanup() -> None:
    """action_scope のネスト、引数優先、例外時の復元を確認する。"""
    collector = EventCollector()

    with collector.action_scope() as outer_id:
        assert outer_id == 1
        e1 = collector.emit(sector_id=1, event_type="cmd", text="外側1")
        e2 = collector.emit(
            sector_id=1,
            event_type="cmd",
            text="明示ID",
            action_id=50,
        )
        with collector.action_scope(99) as inner_id:
            assert inner_id == 99
            e3 = collector.emit(sector_id=1, event_type="cmd", text="内側")
        e4 = collector.emit(sector_id=1, event_type="cmd", text="外側2")

    with pytest.raises(RuntimeError, match="中断"), collector.action_scope() as failing_id:
        assert failing_id == 2
        collector.emit(sector_id=1, event_type="cmd", text="例外前")
        raise RuntimeError("中断")

    e_after = collector.emit(sector_id=1, event_type="cmd", text="スコープ外")

    assert e1.action_id == 1
    assert e2.action_id == 50
    assert e3.action_id == 99
    assert e4.action_id == 1
    assert e_after.action_id == 3


def test_metadata_is_copied_and_drafts_clear() -> None:
    """metadata のコピー保持、drafts の不変タプル返却、clear を確認する。"""
    collector = EventCollector(action_id_factory=lambda: 1)
    source_meta: dict[str, object] = {"coord": {"x": 1, "y": 2}, "amount": 50}

    draft = collector.emit(
        sector_id=1,
        event_type="treasure",
        text="埋蔵金",
        metadata=source_meta,
        visibility=EventVisibility.SECRET,
    )
    source_meta["amount"] = 999

    assert isinstance(draft, EventDraft)
    assert draft.metadata["amount"] == 50
    assert draft.visibility == EventVisibility.SECRET

    snapshot = collector.drafts
    assert isinstance(snapshot, tuple)
    assert len(snapshot) == 1

    collector.clear()
    assert collector.drafts == ()
    assert len(snapshot) == 1


def test_assign_sequences_per_sector_with_initial_offsets() -> None:
    """複数セクター混在時に seq と action_id をセクター別オフセットの次から連番採番する。"""
    collector = EventCollector()
    created_at = datetime(2026, 12, 19, 12, 0, 0, tzinfo=UTC)

    with collector.action_scope():
        draft_a = collector.emit(
            sector_id=10,
            event_type="a",
            text="10-最初のログ",
            metadata={"k": "v"},
        )
        collector.emit(sector_id=10, event_type="a2", text="10-同じ行動")
    collector.emit(sector_id=20, event_type="b", text="20-最初のログ")
    collector.emit(sector_id=10, event_type="c", text="10-次の行動")
    collector.emit(
        sector_id=30,
        event_type="d",
        text="30-オフセット未指定",
        visibility=EventVisibility.SECRET,
    )

    records = collector.assign_sequences(
        global_turn=5,
        created_at=created_at,
        initial_seq_by_sector={10: 3, 20: 7},
        initial_action_id_by_sector={10: 2, 20: 5},
    )

    assert [(r.sector_id, r.global_turn, r.seq, r.action_id, r.event_type) for r in records] == [
        (10, 5, 4, 3, "a"),
        (10, 5, 5, 3, "a2"),
        (20, 5, 8, 6, "b"),
        (10, 5, 6, 4, "c"),
        (30, 5, 1, 1, "d"),
    ]
    assert all(r.created_at == created_at for r in records)
    assert records[4].visibility == EventVisibility.SECRET

    # draft.metadata と record.metadata は別辞書として独立している
    draft_a.metadata["k"] = "mutated"
    assert records[0].metadata["k"] == "v"


def test_subscriber_and_visibility_policy_protocols() -> None:
    """EventSubscriber と VisibilityPolicy の動作およびプロトコル適合を確認する。"""
    created_at = datetime(2026, 12, 19, 12, 0, 0, tzinfo=UTC)
    public_record = EventRecord(
        sector_id=1,
        global_turn=1,
        seq=1,
        event_type="object_change",
        action_id=1,
        text="公開",
        metadata={},
        visibility=EventVisibility.PUBLIC,
        created_at=created_at,
    )
    secret_record = EventRecord(
        sector_id=1,
        global_turn=1,
        seq=2,
        event_type="resource_change",
        action_id=2,
        text="秘匿",
        metadata={},
        visibility=EventVisibility.SECRET,
        created_at=created_at,
    )
    all_records = [public_record, secret_record]

    class _RecordingSubscriber:
        def __init__(self) -> None:
            self.received: list[EventRecord] = []

        def handle_events(self, events: Sequence[EventRecord]) -> None:
            self.received.extend(events)

    subscriber: EventSubscriber = _RecordingSubscriber()
    subscriber.handle_events(all_records)
    assert isinstance(subscriber, _RecordingSubscriber)
    assert subscriber.received == all_records

    policy: VisibilityPolicy = DefaultVisibilityPolicy()
    owner_filtered = policy.filter_records(all_records, ViewerScope.OWNER)
    public_filtered = policy.filter_records(all_records, ViewerScope.PUBLIC)

    assert public_record.id is None
    assert owner_filtered == all_records
    assert owner_filtered is not all_records
    assert public_filtered == [public_record]


def test_core_events_has_no_realms_or_sqlalchemy_imports() -> None:
    """core/events 配下に realms や sqlalchemy の import が含まれないことを確認する。"""
    events_dir = Path(__file__).resolve().parents[2] / "app" / "core" / "events"
    py_files = sorted(events_dir.glob("*.py"))
    assert py_files

    forbidden_prefixes = ("app.realms", "realms", "sqlalchemy")
    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden_prefixes), (
                        f"{py_file.name} に禁止 import があります: {alias.name}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                assert not node.module.startswith(forbidden_prefixes), (
                    f"{py_file.name} に禁止 from-import があります: {node.module}"
                )
