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
    """デフォルト生成器と注入生成器で action_id が発行されることを確認する。"""
    default_collector = EventCollector()
    first = default_collector.emit(sector_id=1, event_type="sample", text="1件目")
    second = default_collector.emit(sector_id=1, event_type="sample", text="2件目")

    assert first.action_id.startswith("act_")
    assert second.action_id.startswith("act_")
    assert first.action_id != second.action_id
    assert first.visibility == EventVisibility.PUBLIC
    assert first.metadata == {}

    counter = 0

    def _factory() -> str:
        nonlocal counter
        counter += 1
        return f"act_det_{counter}"

    deterministic_collector = EventCollector(action_id_factory=_factory)
    d1 = deterministic_collector.emit(sector_id=1, event_type="sample", text="A")
    d2 = deterministic_collector.emit(
        sector_id=1,
        event_type="sample",
        text="B",
        action_id="act_explicit",
    )
    assert d1.action_id == "act_det_1"
    assert d2.action_id == "act_explicit"
    assert counter == 1


def test_action_scope_nesting_explicit_override_and_exception_cleanup() -> None:
    """action_scope のネスト、引数優先、例外時の復元を確認する。"""
    counter = 0

    def _factory() -> str:
        nonlocal counter
        counter += 1
        return f"act_{counter}"

    collector = EventCollector(action_id_factory=_factory)

    with collector.action_scope() as outer_id:
        assert outer_id == "act_1"
        e1 = collector.emit(sector_id=1, event_type="cmd", text="外側1")
        e2 = collector.emit(
            sector_id=1,
            event_type="cmd",
            text="明示ID",
            action_id="act_manual",
        )
        with collector.action_scope("act_nested") as inner_id:
            assert inner_id == "act_nested"
            e3 = collector.emit(sector_id=1, event_type="cmd", text="内側")
        e4 = collector.emit(sector_id=1, event_type="cmd", text="外側2")

    with pytest.raises(RuntimeError, match="中断"), collector.action_scope() as failing_id:
        assert failing_id == "act_2"
        collector.emit(sector_id=1, event_type="cmd", text="例外前")
        raise RuntimeError("中断")

    e_after = collector.emit(sector_id=1, event_type="cmd", text="スコープ外")

    assert e1.action_id == "act_1"
    assert e2.action_id == "act_manual"
    assert e3.action_id == "act_nested"
    assert e4.action_id == "act_1"
    assert e_after.action_id == "act_3"


def test_metadata_is_copied_and_drafts_clear() -> None:
    """metadata のコピー保持、drafts の不変タプル返却、clear を確認する。"""
    collector = EventCollector(action_id_factory=lambda: "act_fixed")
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
    """複数セクター混在時に開始オフセットの次から発行順を保って連番採番する。"""
    counter = 0

    def _factory() -> str:
        nonlocal counter
        counter += 1
        return f"act_{counter}"

    collector = EventCollector(action_id_factory=_factory)
    created_at = datetime(2026, 12, 19, 12, 0, 0, tzinfo=UTC)

    draft_a = collector.emit(
        sector_id=10,
        event_type="a",
        text="10-最初のログ",
        metadata={"k": "v"},
    )
    collector.emit(sector_id=20, event_type="b", text="20-最初のログ")
    collector.emit(sector_id=10, event_type="c", text="10-次のログ")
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
    )

    assert [(r.sector_id, r.global_turn, r.seq, r.event_type) for r in records] == [
        (10, 5, 4, "a"),
        (20, 5, 8, "b"),
        (10, 5, 5, "c"),
        (30, 5, 1, "d"),
    ]
    assert all(r.created_at == created_at for r in records)
    assert records[3].visibility == EventVisibility.SECRET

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
        event_type="town_spawned",
        action_id="act_1",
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
        action_id="act_2",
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
