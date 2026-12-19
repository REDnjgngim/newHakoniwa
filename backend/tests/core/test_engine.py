"""core.engine の単体テスト。"""

import random
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.core.engine import (
    TurnStage,
    build_turn_pipeline,
    run_turn_cycle,
)


@dataclass
class DummyContext:
    """テスト用の最小ターン実行コンテキスト。"""

    rng: random.Random = field(default_factory=lambda: random.Random(0))
    events: list[tuple[str, int]] = field(default_factory=list)
    stage_calls: list[tuple[str, tuple[int, ...]]] = field(default_factory=list)
    rolls: list[int] = field(default_factory=list)


def _make_stage(name: str) -> TurnStage[DummyContext]:
    def _execute(ctx: DummyContext, sector_ids: Sequence[int]) -> None:
        ctx.stage_calls.append((name, tuple(sector_ids)))
        for sector_id in sector_ids:
            ctx.events.append((name, sector_id))

    return TurnStage(name=name, execute=_execute)


def test_build_turn_pipeline_standard_and_extension_insertion() -> None:
    """統一順の標準パイプラインと拡張ステージ差し込み順を確認する。"""
    turn_start = [_make_stage("turn_start")]
    action_and_growth = [_make_stage("command_execution"), _make_stage("tile_growth")]
    settlement_and_closing = [_make_stage("turn_settlement"), _make_stage("ranking_closing")]
    income_and_consumption = [_make_stage("income_and_consumption")]
    post_growth_extensions = [_make_stage("monster_action")]
    post_closing_extensions = [_make_stage("season_judgement")]

    standard_pipeline = build_turn_pipeline(
        turn_start_stages=turn_start,
        action_and_growth_stages=action_and_growth,
        settlement_and_closing_stages=settlement_and_closing,
        income_and_consumption_stages=income_and_consumption,
    )
    assert isinstance(standard_pipeline, tuple)
    assert [stage.name for stage in standard_pipeline] == [
        "turn_start",
        "command_execution",
        "tile_growth",
        "turn_settlement",
        "ranking_closing",
        "income_and_consumption",
    ]

    extended_pipeline = build_turn_pipeline(
        turn_start_stages=turn_start,
        action_and_growth_stages=action_and_growth,
        post_growth_extension_stages=post_growth_extensions,
        settlement_and_closing_stages=settlement_and_closing,
        post_closing_extension_stages=post_closing_extensions,
        income_and_consumption_stages=income_and_consumption,
    )
    assert [stage.name for stage in extended_pipeline] == [
        "turn_start",
        "command_execution",
        "tile_growth",
        "monster_action",
        "turn_settlement",
        "ranking_closing",
        "season_judgement",
        "income_and_consumption",
    ]

    stamina_pipeline = build_turn_pipeline(
        action_and_growth_stages=action_and_growth,
        settlement_and_closing_stages=settlement_and_closing,
        income_and_consumption_stages=income_and_consumption,
    )
    assert [stage.name for stage in stamina_pipeline] == [
        "command_execution",
        "tile_growth",
        "turn_settlement",
        "ranking_closing",
        "income_and_consumption",
    ]


def test_run_turn_cycle_horizontal_loop_order() -> None:
    """ステージ固定・セクター横ループ順で先頭から実行されることを確認する。"""
    pipeline = build_turn_pipeline(
        turn_start_stages=[_make_stage("turn_start")],
        action_and_growth_stages=[
            _make_stage("command_execution"),
            _make_stage("tile_growth"),
        ],
        post_growth_extension_stages=[_make_stage("monster_action")],
        settlement_and_closing_stages=[
            _make_stage("turn_settlement"),
            _make_stage("ranking_closing"),
        ],
        post_closing_extension_stages=[_make_stage("season_judgement")],
        income_and_consumption_stages=[_make_stage("income_and_consumption")],
    )
    ctx = DummyContext()

    run_turn_cycle(pipeline, ctx, sector_ids=[10, 20, 30])

    assert ctx.events == [
        ("turn_start", 10),
        ("turn_start", 20),
        ("turn_start", 30),
        ("command_execution", 10),
        ("command_execution", 20),
        ("command_execution", 30),
        ("tile_growth", 10),
        ("tile_growth", 20),
        ("tile_growth", 30),
        ("monster_action", 10),
        ("monster_action", 20),
        ("monster_action", 30),
        ("turn_settlement", 10),
        ("turn_settlement", 20),
        ("turn_settlement", 30),
        ("ranking_closing", 10),
        ("ranking_closing", 20),
        ("ranking_closing", 30),
        ("season_judgement", 10),
        ("season_judgement", 20),
        ("season_judgement", 30),
        ("income_and_consumption", 10),
        ("income_and_consumption", 20),
        ("income_and_consumption", 30),
    ]


def test_run_turn_cycle_empty_and_single_sector() -> None:
    """空ステージ・空セクター・単一セクターで安全に動作することを確認する。"""
    stages = [_make_stage("command_execution"), _make_stage("tile_growth")]

    # 空ステージ列
    ctx_empty_stages = DummyContext()
    run_turn_cycle([], ctx_empty_stages, sector_ids=[1, 2])
    assert ctx_empty_stages.stage_calls == []
    assert ctx_empty_stages.events == []

    # 空セクター列
    ctx_empty_sectors = DummyContext()
    run_turn_cycle(stages, ctx_empty_sectors, sector_ids=[])
    assert ctx_empty_sectors.stage_calls == [
        ("command_execution", ()),
        ("tile_growth", ()),
    ]
    assert ctx_empty_sectors.events == []

    # 単一セクター
    ctx_single = DummyContext()
    run_turn_cycle(stages, ctx_single, sector_ids=[99])
    assert ctx_single.stage_calls == [
        ("command_execution", (99,)),
        ("tile_growth", (99,)),
    ]
    assert ctx_single.events == [
        ("command_execution", 99),
        ("tile_growth", 99),
    ]


def test_run_turn_cycle_deterministic_with_injected_rng() -> None:
    """固定シードの random.Random を ctx 経由で注入すると決定論的に再現できることを確認する。"""

    def _shuffled_execution(ctx: DummyContext, sector_ids: Sequence[int]) -> None:
        shuffled_sectors = list(sector_ids)
        ctx.rng.shuffle(shuffled_sectors)
        for sector_id in shuffled_sectors:
            ctx.rolls.append(ctx.rng.randint(1, 1000))
            ctx.events.append(("command_execution", sector_id))

    stages = [TurnStage(name="command_execution", execute=_shuffled_execution)]

    ctx_first = DummyContext(rng=random.Random(12345))
    ctx_second = DummyContext(rng=random.Random(12345))
    ctx_different = DummyContext(rng=random.Random(99999))

    run_turn_cycle(stages, ctx_first, sector_ids=[1, 2, 3, 4, 5])
    run_turn_cycle(stages, ctx_second, sector_ids=[1, 2, 3, 4, 5])
    run_turn_cycle(stages, ctx_different, sector_ids=[1, 2, 3, 4, 5])

    assert ctx_first.events == ctx_second.events
    assert ctx_first.rolls == ctx_second.rolls
    assert (ctx_first.events, ctx_first.rolls) != (ctx_different.events, ctx_different.rolls)
