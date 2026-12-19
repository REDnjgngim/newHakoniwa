"""イベント閲覧スコープと可視性フィルタポリシー。"""

from collections.abc import Sequence
from enum import StrEnum
from typing import Protocol

from app.core.events.models import EventRecord, EventVisibility


class ViewerScope(StrEnum):
    """イベント閲覧者の権限スコープ。"""

    OWNER = "owner"
    PUBLIC = "public"


class VisibilityPolicy(Protocol):
    """閲覧スコープに応じてイベント列を絞り込むポリシープロトコル。"""

    def filter_records(
        self,
        records: Sequence[EventRecord],
        viewer_scope: ViewerScope,
    ) -> list[EventRecord]: ...


class DefaultVisibilityPolicy:
    """``OWNER`` は全件、``PUBLIC`` は公開イベントのみを返す既定ポリシー。"""

    def filter_records(
        self,
        records: Sequence[EventRecord],
        viewer_scope: ViewerScope,
    ) -> list[EventRecord]:
        """閲覧スコープに従ってイベント列をフィルタして返す。"""
        if viewer_scope == ViewerScope.OWNER:
            return list(records)
        return [record for record in records if record.visibility == EventVisibility.PUBLIC]
