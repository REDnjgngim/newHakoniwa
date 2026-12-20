from collections.abc import Sequence
from datetime import timedelta

from app.core.engine import TurnStage, run_turn_cycle
from app.core.events import EventVisibility
from app.core.hex import OffsetCoord
from app.realms.classic.config import (
    MAX_FOOD,
    MAX_FUNDS,
    NATURAL_TOWN_SPAWN_PERMILLE,
    OIL_FIELD_DEPLETION_PERMILLE,
    OIL_FIELD_INCOME_FUNDS,
    SURFACE_LAYER_ID,
    TOWN_INITIAL_SCALE,
    TOWN_MAX_SCALE,
    TURN_INTERVAL_HOURS,
    WOODS_MAX_SCALE,
)
from app.realms.classic.engine import (
    ClassicWorldState,
    MapObjectState,
    build_classic_turn_pipeline,
)
from app.realms.classic.engine.stages import (
    execute_commands_stage,
    execute_income_and_consumption,
    execute_ranking_closing,
    execute_tile_growth,
    execute_turn_settlement,
    execute_turn_start,
)
from app.realms.classic.logs.events import (
    ClassicEventType,
    ObjectChangeAction,
    ObjectChangeCause,
    ResourceChangeCause,
    ResourceType,
)
from tests.realms.classic.engine.factories import (
    find_seed_for_roll,
    make_reservation,
    make_sector,
    make_world,
)


def test_turn_start_increments_turn_updates_next_turn_at_and_resets_flags() -> None:
    """ターン開始ステージでターン加算・次回更新時刻更新・誘致フラグリセットが行われることを確認する。"""
    sector = make_sector(1)
    sector.attraction_active_this_turn = True
    world = make_world([sector])

    execute_turn_start(world, [1])

    assert world.global_turn == 11
    assert world.next_turn_at == world.now + timedelta(hours=TURN_INTERVAL_HOURS)
    assert world.sectors[1].attraction_active_this_turn is False


def test_command_execution_normal_fast_stack_and_discard_on_failure() -> None:
    """予約消化の FAST 連続・NG 破棄繰り上げ・NORMAL 1回終了および stackCount 減算を確認する。"""
    sector = make_sector(1, funds=1000, food=20000)
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    sector.set_terrain(OffsetCoord(1, 0), "wasteland")
    sector.set_terrain(OffsetCoord(2, 0), "wasteland")
    sector.set_terrain(OffsetCoord(3, 0), "plains")
    sector.reservations = [
        # 1. 海に対して農場整備 -> NG 破棄され次へ繰り上げ
        make_reservation(
            "bad-farm",
            "FARM",
            OffsetCoord(0, 0),
            estimated_turn=1,
            estimated_funds_delta=-20,
        ),
        # 2. FAST 地ならし stackCount=2 -> 同一ターン内で 2 回消化
        make_reservation(
            "fast-level",
            "LEVELING_FAST",
            OffsetCoord(1, 0),
            params={"stackCount": 2},
            estimated_turn=1,
            estimated_funds_delta=-200,
        ),
        # 3. FAST 食料輸出 -> 1 回実行後に次へ
        make_reservation(
            "fast-export",
            "EXPORT_FOOD",
            params={"exportAmount": 10000},
            estimated_turn=1,
            estimated_funds_delta=10,
        ),
        # 4. NORMAL 誘致活動 stackCount=3 -> 1 回だけ実行し stackCount=2 で残り終了
        make_reservation(
            "normal-recruit",
            "RECRUIT",
            params={"stackCount": 3},
            estimated_turn=1,
            estimated_funds_delta=-1000,
        ),
        # 5. 後続 NORMAL は同ターンでは未消化
        make_reservation(
            "next-farm",
            "FARM",
            OffsetCoord(3, 0),
            estimated_turn=2,
            estimated_funds_delta=-20,
        ),
    ]
    # 誘致(1000億)が払えるよう資金を調整: 1000 - 200(FAST*2) + 10(輸出) = 810 なので 1200 で開始
    sector.funds = 1200
    world = make_world([sector], seed=42)

    execute_commands_stage(world, [1])

    assert sector.get_terrain(OffsetCoord(1, 0)).type == "plains"
    assert sector.food == 10000
    assert sector.attraction_active_this_turn is True
    assert sector.funds == 1200 - 200 + 10 - 1000
    assert [res.command_uid for res in sector.reservations] == ["normal-recruit", "next-farm"]
    assert sector.reservations[0].params == {"stackCount": 2}
    assert sector.get_object(OffsetCoord(3, 0)) is None


def test_command_execution_normal_stack_two_decrements_to_one_without_stack_key() -> None:
    """NORMAL の stackCount=2 が 1 回消化後に stackCount キー除去へ正規化されることを確認する。"""
    sector = make_sector(1, funds=2000)
    sector.reservations = [
        make_reservation(
            "recruit-2",
            "RECRUIT",
            params={"stackCount": 2},
            estimated_turn=1,
            estimated_funds_delta=-1000,
        )
    ]
    world = make_world([sector])

    execute_commands_stage(world, [1])
    assert len(sector.reservations) == 1
    assert sector.reservations[0].params is None


def test_tile_growth_food_shortage_priority_and_town_removal() -> None:
    """食料不足が誘致より優先され、人口 0 になった村が削除されることを確認する。"""
    sector = make_sector(1, width=2, height=2, food=0)
    sector.attraction_active_this_turn = True
    sector.set_object(
        MapObjectState(
            object_id=1,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=100,
        )
    )
    world = make_world([sector], seed=7)

    execute_tile_growth(world, [1])
    assert sector.get_object(OffsetCoord(0, 0)) is None


def test_tile_growth_attracted_city_and_woods_and_oil_field() -> None:
    """誘致中の都市成長・森成長・海底油田の収入と 4% 枯渇を確認する。"""
    # 4% 枯渇が起きるシードを探索する
    deplete_seed = None
    for candidate in range(500):
        sector = make_sector(1, width=2, height=2, default_terrain="sea", funds=0, food=1000)
        sector.set_object(
            MapObjectState(
                object_id=2,
                layer_id=SURFACE_LAYER_ID,
                coord_x=0,
                coord_y=0,
                object_type="oil_field",
            )
        )
        world = make_world([sector], seed=candidate)
        execute_tile_growth(world, [1])
        if sector.get_object(OffsetCoord(0, 0)) is None:
            deplete_seed = candidate
            assert sector.funds == 1000
            break
    assert deplete_seed is not None

    # 誘致時の都市成長と森成長
    sector2 = make_sector(1, width=2, height=2, default_terrain="plains", food=1000)
    sector2.attraction_active_this_turn = True
    sector2.set_object(
        MapObjectState(
            object_id=3,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=19900,
        )
    )
    sector2.set_object(
        MapObjectState(
            object_id=4,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="woods",
            scale=19950,
        )
    )
    world2 = make_world([sector2], seed=3)
    execute_tile_growth(world2, [1])

    city = sector2.get_object(OffsetCoord(0, 0))
    woods = sector2.get_object(OffsetCoord(1, 0))
    assert city is not None
    assert city.scale is not None
    assert 19900 <= city.scale <= TOWN_MAX_SCALE
    assert woods is not None
    assert woods.scale == WOODS_MAX_SCALE


def test_tile_growth_prevents_same_turn_natural_town_chain() -> None:
    """自然村発生が開始時スナップショットのみで判定され、同一ターン内で連鎖しないことを確認する。"""
    # (0,0) にのみ農場があり、(1,0)->(2,0)->(3,0) と平地が並ぶ 4x1 マップ。
    # どのシードを使っても、(0,0) に隣接しない (2,0), (3,0) には同一ターンで自然発生しない。
    for seed in range(20):
        sector = make_sector(1, width=4, height=1, default_terrain="plains", food=1000)
        sector.set_object(
            MapObjectState(
                object_id=5,
                layer_id=SURFACE_LAYER_ID,
                coord_x=0,
                coord_y=0,
                object_type="farm",
                scale=10000,
            )
        )
        world = make_world([sector], seed=seed)
        execute_tile_growth(world, [1])
        assert sector.get_object(OffsetCoord(2, 0)) is None
        assert sector.get_object(OffsetCoord(3, 0)) is None


def test_turn_settlement_converts_excess_food_before_capping_funds_and_recalculates() -> None:
    """食料超過換金が資金上限切り捨て前に行われ、ステータスが再集計されることを確認する。"""
    sector = make_sector(1, width=3, height=2, default_terrain="plains", funds=9995, food=1005900)
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    sector.set_terrain(OffsetCoord(1, 0), "shallow")
    sector.set_object(
        MapObjectState(
            object_id=6,
            layer_id=SURFACE_LAYER_ID,
            coord_x=2,
            coord_y=0,
            object_type="town",
            scale=15000,
        )
    )
    sector.set_object(
        MapObjectState(
            object_id=7,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=1,
            object_type="farm",
            scale=10000,
        )
    )
    sector.set_object(
        MapObjectState(
            object_id=8,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=1,
            object_type="factory",
            scale=3000,
        )
    )
    world = make_world([sector])

    execute_turn_settlement(world, [1])

    # 超過 6,000 トン -> +6 億 (9995 + 6 = 10001) -> 上限 9999 へ切り捨て
    assert sector.food == MAX_FOOD
    assert sector.funds == MAX_FUNDS
    assert sector.area == 4
    assert sector.population == 15000
    assert sector.farm == 10000
    assert sector.factory == 3000
    assert sector.mine == 0
    assert sector.unemployed == 2000


def test_ranking_closing_sorts_by_population_desc_and_previous_rank_asc() -> None:
    """人口降順・同値時は更新直前順位昇順（同順位は sector_id 昇順）を確認する。"""
    s1 = make_sector(1, population=5000, rank=3)
    s2 = make_sector(2, population=10000, rank=1)
    s3 = make_sector(3, population=5000, rank=2)
    s4 = make_sector(4, population=5000, rank=3)
    world = make_world([s1, s2, s3, s4])

    execute_ranking_closing(world, [1, 2, 3, 4])

    assert s2.rank == 1
    assert s3.rank == 2
    assert s1.rank == 3
    assert s4.rank == 4


def test_income_and_consumption_truncates_fractions_and_does_not_cap() -> None:
    """収支処理の端数切り捨て・人口上限および上限切り捨て非実施を確認する。"""
    sector = make_sector(
        1,
        population=12550,
        funds=9990,
        food=999000,
        farm=10099,
        factory=2000,
        mine=1500,
    )
    world = make_world([sector])

    execute_income_and_consumption(world, [1])

    # 食料生産: min(12550, 10099) -> 10000 トン
    # 資金収入: min(12550 - 10099 = 2451, 3500) -> 2451 // 1000 = +2 億
    # 食料消費: 12550 * 20 // 100 = 2510 トン
    # 結果: food = 999000 + 10000 - 2510 = 1006490 (上限未切り捨て), funds = 9992
    assert sector.food == 1006490
    assert sector.funds == 9992


def test_full_turn_pipeline_and_extension_hooks_execute_in_unified_order() -> None:
    """統一パイプライン順と拡張差し込みフックが正しく実行されることを確認する。"""
    sector = make_sector(1, width=3, height=3, default_terrain="plains", funds=500, food=5000)
    sector.set_object(
        MapObjectState(
            object_id=9,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=2000,
        )
    )
    sector.recalculate_stats()
    sector.reservations = [
        make_reservation(
            "build-farm",
            "FARM",
            OffsetCoord(1, 0),
            estimated_turn=1,
            estimated_funds_delta=-20,
        )
    ]
    world = make_world([sector], seed=1)

    events: list[str] = []

    def _post_growth_hook(ctx: ClassicWorldState, _sector_ids: Sequence[int]) -> None:
        events.append(f"post_growth:turn={ctx.global_turn}")

    def _post_closing_hook(ctx: ClassicWorldState, _sector_ids: Sequence[int]) -> None:
        events.append(f"post_closing:rank={ctx.sectors[1].rank}")

    pipeline = build_classic_turn_pipeline(
        post_growth_extension_stages=(
            TurnStage(name="post_growth_hook", execute=_post_growth_hook),
        ),
        post_closing_extension_stages=(
            TurnStage(name="post_closing_hook", execute=_post_closing_hook),
        ),
    )
    run_turn_cycle(pipeline, world, [1])

    assert world.global_turn == 11
    assert sector.reservations == []
    assert sector.farm == 10000
    assert sector.rank == 1
    assert events == ["post_growth:turn=11", "post_closing:rank=1"]


def test_tile_growth_emits_town_woods_and_oil_events() -> None:
    """自然村発生・村消滅・人口増減・森成長・油田収益/枯渇のイベント発行仕様を確認する。"""
    # 1. 村消滅（食料不足）
    s_vanish = make_sector(1, width=1, height=1, food=0)
    s_vanish.set_object(
        MapObjectState(
            object_id=10,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=100,
        )
    )
    w_vanish = make_world([s_vanish], seed=7)
    execute_tile_growth(w_vanish, [1])
    assert len(w_vanish.events.drafts) == 1
    vanished = w_vanish.events.drafts[0]
    assert vanished.event_type == ClassicEventType.OBJECT_CHANGE
    assert vanished.metadata["object_id"] == 10
    assert vanished.metadata["object_type"] == "town"
    assert vanished.metadata["action"] == ObjectChangeAction.REMOVED
    assert vanished.metadata["coord"] == {"x": 0, "y": 0}
    assert vanished.metadata["before_scale"] == 100
    assert vanished.metadata["after_scale"] == 0
    assert vanished.metadata["cause"] == ObjectChangeCause.FOOD_SHORTAGE

    # 2. 人口増加（通常成長 / 誘致成長）および変化なし都市・上限到達森の非発行
    s_pop = make_sector(1, width=2, height=1, food=1000)
    s_pop.set_object(
        MapObjectState(
            object_id=11,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=500,
        )
    )
    s_pop.set_object(
        MapObjectState(
            object_id=12,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="woods",
            scale=WOODS_MAX_SCALE,
        )
    )
    w_pop = make_world([s_pop], seed=1)
    execute_tile_growth(w_pop, [1])
    pop_drafts = [
        d
        for d in w_pop.events.drafts
        if d.event_type == ClassicEventType.OBJECT_CHANGE
        and d.metadata.get("cause") != ObjectChangeCause.NATURAL_SPAWN
    ]
    assert len(pop_drafts) == 1
    assert pop_drafts[0].metadata["object_id"] == 11
    assert pop_drafts[0].metadata["object_type"] == "town"
    assert pop_drafts[0].metadata["action"] == ObjectChangeAction.UPDATED
    assert pop_drafts[0].metadata["coord"] == {"x": 0, "y": 0}
    assert pop_drafts[0].metadata["cause"] == ObjectChangeCause.NATURAL_GROWTH
    before_scale = pop_drafts[0].metadata["before_scale"]
    after_scale = pop_drafts[0].metadata["after_scale"]
    assert isinstance(before_scale, int) and isinstance(after_scale, int)
    assert pop_drafts[0].metadata["delta"] == after_scale - before_scale
    assert all(d.metadata.get("object_type") != "woods" for d in w_pop.events.drafts)

    # 変化なし都市（非誘致・都市閾値以上）と上限森は一切発行しない
    s_stable = make_sector(1, width=2, height=1, default_terrain="wasteland", food=1000)
    s_stable.set_object(
        MapObjectState(
            object_id=13,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=12000,
        )
    )
    s_stable.set_object(
        MapObjectState(
            object_id=14,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="woods",
            scale=WOODS_MAX_SCALE,
        )
    )
    w_stable = make_world([s_stable], seed=1)
    execute_tile_growth(w_stable, [1])
    assert w_stable.events.drafts == ()

    # 誘致成長と森成長
    s_attract = make_sector(1, width=2, height=1, default_terrain="wasteland", food=1000)
    s_attract.attraction_active_this_turn = True
    s_attract.set_object(
        MapObjectState(
            object_id=15,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=500,
        )
    )
    s_attract.set_object(
        MapObjectState(
            object_id=16,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="woods",
            scale=19950,
        )
    )
    w_attract = make_world([s_attract], seed=2)
    execute_tile_growth(w_attract, [1])
    by_obj = {str(d.metadata["object_type"]): d for d in w_attract.events.drafts}
    assert by_obj["town"].event_type == ClassicEventType.OBJECT_CHANGE
    assert by_obj["town"].metadata["action"] == ObjectChangeAction.UPDATED
    assert by_obj["town"].metadata["cause"] == ObjectChangeCause.ATTRACTED_GROWTH
    woods_ev = by_obj["woods"]
    assert woods_ev.event_type == ClassicEventType.OBJECT_CHANGE
    assert woods_ev.metadata["object_id"] == 16
    assert woods_ev.metadata["object_type"] == "woods"
    assert woods_ev.metadata["action"] == ObjectChangeAction.UPDATED
    assert woods_ev.metadata["coord"] == {"x": 1, "y": 0}
    assert woods_ev.metadata["before_scale"] == 19950
    assert woods_ev.metadata["after_scale"] == WOODS_MAX_SCALE

    # 3. 自然村発生
    spawn_seed = None
    for candidate in range(200):
        s_spawn = make_sector(1, width=2, height=1, default_terrain="plains", food=1000)
        s_spawn.set_object(
            MapObjectState(
                object_id=17,
                layer_id=SURFACE_LAYER_ID,
                coord_x=0,
                coord_y=0,
                object_type="farm",
                scale=10000,
            )
        )
        w_spawn = make_world([s_spawn], seed=candidate)
        execute_tile_growth(w_spawn, [1])
        spawned_obj = s_spawn.get_object(OffsetCoord(1, 0))
        if spawned_obj is not None:
            spawn_seed = candidate
            assert len(w_spawn.events.drafts) == 1
            ev = w_spawn.events.drafts[0]
            assert ev.event_type == ClassicEventType.OBJECT_CHANGE
            assert ev.metadata["object_id"] == spawned_obj.object_id
            assert ev.metadata["object_type"] == "town"
            assert ev.metadata["action"] == ObjectChangeAction.CREATED
            assert ev.metadata["cause"] == ObjectChangeCause.NATURAL_SPAWN
            assert ev.metadata["coord"] == {"x": 1, "y": 0}
            assert ev.metadata["after_scale"] == TOWN_INITIAL_SCALE
            break
    assert spawn_seed is not None or NATURAL_TOWN_SPAWN_PERMILLE == 0

    # 4. 油田収益＋枯渇が同一 action_id
    deplete_seed = find_seed_for_roll(OIL_FIELD_DEPLETION_PERMILLE, should_hit=True)
    s_oil = make_sector(1, width=1, height=1, default_terrain="sea", funds=0, food=1000)
    s_oil.set_object(
        MapObjectState(
            object_id=18,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="oil_field",
        )
    )
    w_oil = make_world([s_oil], seed=deplete_seed)
    execute_tile_growth(w_oil, [1])
    assert len(w_oil.events.drafts) == 2
    oil_income, oil_depleted = w_oil.events.drafts
    assert oil_income.event_type == ClassicEventType.RESOURCE_CHANGE
    assert oil_income.metadata["resource_type"] == ResourceType.FUNDS
    assert oil_income.metadata["delta"] == OIL_FIELD_INCOME_FUNDS
    assert oil_income.metadata["cause"] == ResourceChangeCause.OIL_FIELD_INCOME
    assert oil_income.metadata["object_id"] == 18
    assert oil_income.metadata["object_type"] == "oil_field"
    assert oil_income.metadata["coord"] == {"x": 0, "y": 0}
    assert oil_depleted.event_type == ClassicEventType.OBJECT_CHANGE
    assert oil_depleted.metadata["object_id"] == 18
    assert oil_depleted.metadata["object_type"] == "oil_field"
    assert oil_depleted.metadata["action"] == ObjectChangeAction.REMOVED
    assert oil_depleted.metadata["cause"] == ObjectChangeCause.DEPLETION
    assert oil_depleted.metadata["coord"] == {"x": 0, "y": 0}
    assert oil_income.action_id == oil_depleted.action_id


def test_turn_settlement_and_income_consumption_events() -> None:
    """食料超過換金・資金上限切捨・収支 3 種（SECRET・変動 0 非発行）を確認する。"""
    # 食料超過換金 + 資金上限切捨
    sector = make_sector(1, width=2, height=1, funds=9995, food=1005900)
    world = make_world([sector])
    execute_turn_settlement(world, [1])
    assert len(world.events.drafts) == 3
    food_ev, funds_ev, cap_ev = world.events.drafts
    assert food_ev.metadata["resource_type"] == ResourceType.FOOD
    assert food_ev.metadata["delta"] == -6000
    assert food_ev.metadata["cause"] == ResourceChangeCause.EXCESS_FOOD_CONVERSION
    assert funds_ev.metadata["resource_type"] == ResourceType.FUNDS
    assert funds_ev.metadata["delta"] == 6
    assert funds_ev.metadata["cause"] == ResourceChangeCause.EXCESS_FOOD_CONVERSION
    assert funds_ev.metadata["excess_food"] == 6000
    assert food_ev.action_id == funds_ev.action_id
    assert cap_ev.metadata["resource_type"] == ResourceType.FUNDS
    assert cap_ev.metadata["delta"] == -2
    assert cap_ev.metadata["after_value"] == MAX_FUNDS
    assert cap_ev.metadata["cause"] == ResourceChangeCause.FUNDS_CAP
    assert cap_ev.action_id != food_ev.action_id

    # 収支 3 種（SECRET）
    s_inc = make_sector(
        1, population=12550, funds=100, food=5000, farm=10099, factory=2000, mine=1500
    )
    w_inc = make_world([s_inc])
    execute_income_and_consumption(w_inc, [1])
    assert len(w_inc.events.drafts) == 3
    assert all(d.visibility == EventVisibility.SECRET for d in w_inc.events.drafts)
    prod, income, cons = w_inc.events.drafts
    assert prod.metadata["cause"] == ResourceChangeCause.FOOD_PRODUCTION
    assert prod.metadata["resource_type"] == ResourceType.FOOD
    assert prod.metadata["delta"] == 10000
    assert income.metadata["cause"] == ResourceChangeCause.FUNDS_INCOME
    assert income.metadata["resource_type"] == ResourceType.FUNDS
    assert income.metadata["delta"] == 2
    assert cons.metadata["cause"] == ResourceChangeCause.FOOD_CONSUMPTION
    assert cons.metadata["resource_type"] == ResourceType.FOOD
    assert cons.metadata["delta"] == -2510
    assert "planned_consumption" not in cons.metadata

    # 変動 0 は非発行、実消費量 != 予定消費量は planned_consumption を記録
    s_zero = make_sector(1, population=0, funds=100, food=0, farm=0, factory=0, mine=0)
    w_zero = make_world([s_zero])
    execute_income_and_consumption(w_zero, [1])
    assert w_zero.events.drafts == ()

    s_short = make_sector(1, population=1000, funds=0, food=50, farm=0, factory=0, mine=0)
    w_short = make_world([s_short])
    execute_income_and_consumption(w_short, [1])
    assert len(w_short.events.drafts) == 1
    short_cons = w_short.events.drafts[0]
    assert short_cons.visibility == EventVisibility.SECRET
    assert short_cons.metadata["delta"] == -50
    assert short_cons.metadata["after_value"] == 0
    assert short_cons.metadata["planned_consumption"] == 200
