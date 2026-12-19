from collections.abc import Sequence
from datetime import timedelta

from app.realms.classic.config import TURN_INTERVAL_HOURS
from app.realms.classic.engine.state import ClassicWorldState


def execute_turn_start(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """ターン開始処理（グローバルターン加算・次回更新時刻更新・ターン内状態初期化）。"""
    world.global_turn += 1
    world.next_turn_at = world.now + timedelta(hours=TURN_INTERVAL_HOURS)

    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        sector.attraction_active_this_turn = False
