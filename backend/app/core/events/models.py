"""箱庭ルール・DB 非依存のイベントモデルおよび購読プロトコル。"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol


class EventVisibility(StrEnum):
    """イベントの可視性区分。"""

    PUBLIC = "public"
    SECRET = "secret"


@dataclass(frozen=True, slots=True)
class EventDraft:
    """連番・確定時刻の採番前イベント。"""

    sector_id: int
    event_type: str
    action_id: int
    text: str
    metadata: dict[str, object]
    visibility: EventVisibility = EventVisibility.PUBLIC


@dataclass(frozen=True, slots=True)
class EventRecord:
    """``global_turn``・``seq``・``created_at`` が確定したイベント。"""

    sector_id: int
    global_turn: int
    seq: int
    event_type: str
    action_id: int
    text: str
    metadata: dict[str, object]
    visibility: EventVisibility
    created_at: datetime
    id: int | None = None


class EventSubscriber(Protocol):
    """確定済みイベント列を受け取る下流購読者プロトコル。"""

    def handle_events(self, events: Sequence[EventRecord]) -> None: ...
