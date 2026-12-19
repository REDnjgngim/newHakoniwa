"""箱庭ルール非依存の汎用ターン処理ランナー。"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TurnStage[ContextT]:
    """ターン処理の1ステージを表す不変定義。

    Attributes:
        name: ログや識別用のステージ名。
        execute: コンテキストと対象セクターID列を受け取り、横ループ処理を実行する関数。
    """

    name: str
    execute: Callable[[ContextT, Sequence[int]], None]


def build_turn_pipeline[ContextT](
    *,
    turn_start_stages: Sequence[TurnStage[ContextT]] = (),
    action_and_growth_stages: Sequence[TurnStage[ContextT]],
    post_growth_extension_stages: Sequence[TurnStage[ContextT]] = (),
    settlement_and_closing_stages: Sequence[TurnStage[ContextT]],
    post_closing_extension_stages: Sequence[TurnStage[ContextT]] = (),
    income_and_consumption_stages: Sequence[TurnStage[ContextT]],
) -> tuple[TurnStage[ContextT], ...]:
    """ターン処理パイプラインを組み立てる。

    1. ``turn_start_stages``（ターン番号加算・更新時刻設定などのターン開始処理）
    2. ``action_and_growth_stages``（コマンド実行・成長など当ターンの行動と盤面変化）
    3. ``post_growth_extension_stages``（成長直後・集計前に差し込む箱庭固有拡張）
    4. ``settlement_and_closing_stages``（上限確定・再集計・ランキング等の集計とターン締め）
    5. ``post_closing_extension_stages``（ターン締め直後に差し込む箱庭固有拡張）
    6. ``income_and_consumption_stages``（収支反映・食料消費）
    """
    return (
        *turn_start_stages,
        *action_and_growth_stages,
        *post_growth_extension_stages,
        *settlement_and_closing_stages,
        *post_closing_extension_stages,
        *income_and_consumption_stages,
    )


def run_turn_cycle[ContextT](
    stages: Sequence[TurnStage[ContextT]],
    ctx: ContextT,
    sector_ids: Sequence[int],
) -> None:
    """各ステージへセクターID列を渡し、先頭から順に横ループ実行する。"""
    for stage in stages:
        stage.execute(ctx, sector_ids)
