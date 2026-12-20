"""インメモリのイベント収集バッファと連番採番器。"""

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import datetime
from itertools import count

from app.core.events.models import EventDraft, EventRecord, EventVisibility


class EventCollector:
    """同一ターン内のイベントを順序どおり蓄積し、セクターごとに連番採番する。"""

    def __init__(self, action_id_factory: Callable[[], int] | None = None) -> None:
        self._action_id_factory: Callable[[], int] = (
            action_id_factory if action_id_factory is not None else count(1).__next__
        )
        self._drafts: list[EventDraft] = []
        self._action_scope_stack: list[int] = []

    @contextmanager
    def action_scope(self, action_id: int | None = None) -> Iterator[int]:
        """同一の ``action_id`` で複数イベントを束ねるスコープを開く。"""
        scoped_id = action_id if action_id is not None else self._action_id_factory()
        self._action_scope_stack.append(scoped_id)
        try:
            yield scoped_id
        finally:
            self._action_scope_stack.pop()

    def emit(
        self,
        *,
        sector_id: int,
        event_type: str,
        text: str,
        metadata: Mapping[str, object] | None = None,
        visibility: EventVisibility = EventVisibility.PUBLIC,
        action_id: int | None = None,
    ) -> EventDraft:
        """採番前イベントをバッファへ追加して返す。"""
        if action_id is not None:
            resolved_action_id = action_id
        elif self._action_scope_stack:
            resolved_action_id = self._action_scope_stack[-1]
        else:
            resolved_action_id = self._action_id_factory()

        draft = EventDraft(
            sector_id=sector_id,
            event_type=event_type,
            action_id=resolved_action_id,
            text=text,
            # 呼び出し元の辞書が後から書き換えられてもイベント内容が変わらないようコピーする
            metadata=dict(metadata) if metadata is not None else {},
            visibility=visibility,
        )
        self._drafts.append(draft)
        return draft

    @property
    def drafts(self) -> tuple[EventDraft, ...]:
        """現在バッファに蓄積されている採番前イベントのスナップショット。"""
        return tuple(self._drafts)

    def clear(self) -> None:
        """蓄積済みの採番前イベントをすべて破棄する。"""
        self._drafts.clear()

    def assign_sequences(
        self,
        *,
        global_turn: int,
        created_at: datetime,
        initial_seq_by_sector: Mapping[int, int] | None = None,
        initial_action_id_by_sector: Mapping[int, int] | None = None,
    ) -> list[EventRecord]:
        """セクターごとの既存最大 ``seq``・``action_id`` の次から連番採番し、発行順に返す。"""
        next_seq_by_sector: dict[int, int] = {}
        next_action_id_by_sector: dict[int, int] = {}
        action_id_map_by_sector: dict[int, dict[int, int]] = {}
        records: list[EventRecord] = []

        for draft in self._drafts:
            if draft.sector_id in next_seq_by_sector:
                last_seq = next_seq_by_sector[draft.sector_id]
            elif initial_seq_by_sector is not None:
                last_seq = initial_seq_by_sector.get(draft.sector_id, 0)
            else:
                last_seq = 0

            seq = last_seq + 1
            next_seq_by_sector[draft.sector_id] = seq

            sector_action_map = action_id_map_by_sector.setdefault(draft.sector_id, {})
            if draft.action_id in sector_action_map:
                resolved_action_id = sector_action_map[draft.action_id]
            else:
                if draft.sector_id in next_action_id_by_sector:
                    last_action_id = next_action_id_by_sector[draft.sector_id]
                elif initial_action_id_by_sector is not None:
                    last_action_id = initial_action_id_by_sector.get(draft.sector_id, 0)
                else:
                    last_action_id = 0
                resolved_action_id = last_action_id + 1
                next_action_id_by_sector[draft.sector_id] = resolved_action_id
                sector_action_map[draft.action_id] = resolved_action_id

            records.append(
                EventRecord(
                    sector_id=draft.sector_id,
                    global_turn=global_turn,
                    seq=seq,
                    event_type=draft.event_type,
                    action_id=resolved_action_id,
                    text=draft.text,
                    metadata=dict(draft.metadata),
                    visibility=draft.visibility,
                    created_at=created_at,
                )
            )

        return records
