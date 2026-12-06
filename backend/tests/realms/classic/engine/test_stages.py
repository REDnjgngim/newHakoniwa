import random
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from app.core.engine import TurnStage, run_turn_cycle
from app.core.hex import OffsetCoord
from app.realms.classic.config import (
    MAX_FOOD,
    MAX_FUNDS,
    SURFACE_LAYER_ID,
    TOWN_MAX_SCALE,
    TURN_INTERVAL_HOURS,
    WOODS_MAX_SCALE,
)
from app.realms.classic.engine import (
    ClassicWorldState,
    MapObjectState,
    ReservationState,
    SectorState,
    TerrainCellState,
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
from app.realms.classic.masters.cache import CachedCommandMaster
from app.realms.classic.masters.definitions import COMMAND_MASTERS


def _make_sector(
    sector_id: int = 1,
    *,
    width: int = 4,
    height: int = 4,
    default_terrain: str = "plains",
    population: int = 0,
    funds: int = 1000,
    food: int = 10000,
    farm: int = 0,
    factory: int = 0,
    mine: int = 0,
) -> SectorState:
    return SectorState(
        sector_id=sector_id,
        map_width=width,
        map_height=height,
        is_torus=False,
        rank=1,
        population=population,
        funds=funds,
        food=food,
        area=width * height,
        farm=farm,
        factory=factory,
        mine=mine,
        unemployed=max(0, population - (farm + factory + mine)),
        terrain_grid=[
            [TerrainCellState(type=default_terrain) for _ in range(width)] for _ in range(height)
        ],
    )


def _make_world(sectors: Sequence[SectorState], *, seed: int = 1) -> ClassicWorldState:
    command_masters = {
        row["command_code"]: CachedCommandMaster(
            command_code=row["command_code"],
            name=row["name"],
            command_type=row["command_type"],
            has_coordinate=row["has_coordinate"],
            cost=row["cost"],
        )
        for row in COMMAND_MASTERS
    }
    now = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
    return ClassicWorldState(
        global_turn=10,
        next_turn_at=now,
        now=now,
        sectors={sector.sector_id: sector for sector in sectors},
        command_masters=command_masters,
        rng=random.Random(seed),
    )


def test_turn_start_increments_turn_updates_next_turn_at_and_resets_flags() -> None:
    """ターン開始ステージでターン加算・次回更新時刻更新・誘致フラグリセットが行われることを確認する。"""
    sector = _make_sector(1)
    sector.attraction_active_this_turn = True
    world = _make_world([sector])

    execute_turn_start(world, [1])

    assert world.global_turn == 11
    assert world.next_turn_at == world.now + timedelta(hours=TURN_INTERVAL_HOURS)
    assert world.sectors[1].attraction_active_this_turn is False


def test_command_execution_normal_fast_stack_and_discard_on_failure() -> None:
    """予約消化の FAST 連続・NG 破棄繰り上げ・NORMAL 1回終了および stackCount 減算を確認する。"""
    sector = _make_sector(1, funds=1000, food=20000)
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    sector.set_terrain(OffsetCoord(1, 0), "wasteland")
    sector.set_terrain(OffsetCoord(2, 0), "wasteland")
    sector.set_terrain(OffsetCoord(3, 0), "plains")
    sector.reservations = [
        # 1. 海に対して農場整備 -> NG 破棄され次へ繰り上げ
        ReservationState(
            command_uid="bad-farm",
            command_code="FARM",
            coord_x=0,
            coord_y=0,
            params=None,
            summary_text=None,
            estimated_turn=1,
            estimated_funds_delta=-20,
        ),
        # 2. FAST 地ならし stackCount=2 -> 同一ターン内で 2 回消化
        ReservationState(
            command_uid="fast-level",
            command_code="LEVELING_FAST",
            coord_x=1,
            coord_y=0,
            params={"stackCount": 2},
            summary_text=None,
            estimated_turn=1,
            estimated_funds_delta=-200,
        ),
        # 3. FAST 食料輸出 -> 1 回実行後に次へ
        ReservationState(
            command_uid="fast-export",
            command_code="EXPORT_FOOD",
            coord_x=None,
            coord_y=None,
            params={"exportAmount": 10000},
            summary_text=None,
            estimated_turn=1,
            estimated_funds_delta=10,
        ),
        # 4. NORMAL 誘致活動 stackCount=3 -> 1 回だけ実行し stackCount=2 で残り終了
        ReservationState(
            command_uid="normal-recruit",
            command_code="RECRUIT",
            coord_x=None,
            coord_y=None,
            params={"stackCount": 3},
            summary_text=None,
            estimated_turn=1,
            estimated_funds_delta=-1000,
        ),
        # 5. 後続 NORMAL は同ターンでは未消化
        ReservationState(
            command_uid="next-farm",
            command_code="FARM",
            coord_x=3,
            coord_y=0,
            params=None,
            summary_text=None,
            estimated_turn=2,
            estimated_funds_delta=-20,
        ),
    ]
    # 誘致(1000億)が払えるよう資金を調整: 1000 - 200(FAST*2) + 10(輸出) = 810 なので 1200 で開始
    sector.funds = 1200
    world = _make_world([sector], seed=42)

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
    sector = _make_sector(1, funds=2000)
    sector.reservations = [
        ReservationState(
            command_uid="recruit-2",
            command_code="RECRUIT",
            coord_x=None,
            coord_y=None,
            params={"stackCount": 2},
            summary_text=None,
            estimated_turn=1,
            estimated_funds_delta=-1000,
        )
    ]
    world = _make_world([sector])

    execute_commands_stage(world, [1])
    assert len(sector.reservations) == 1
    assert sector.reservations[0].params is None


def test_tile_growth_food_shortage_priority_and_town_removal() -> None:
    """食料不足が誘致より優先され、人口 0 になった村が削除されることを確認する。"""
    sector = _make_sector(1, width=2, height=2, food=0)
    sector.attraction_active_this_turn = True
    sector.set_object(
        MapObjectState(
            object_id="small-town",
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=100,
        )
    )
    world = _make_world([sector], seed=7)

    execute_tile_growth(world, [1])
    assert sector.get_object(OffsetCoord(0, 0)) is None


def test_tile_growth_attracted_city_and_woods_and_oil_field() -> None:
    """誘致中の都市成長・森成長・海底油田の収入と 4% 枯渇を確認する。"""
    # 4% 枯渇が起きるシードを探索する
    deplete_seed = None
    for candidate in range(500):
        sector = _make_sector(1, width=2, height=2, default_terrain="sea", funds=0, food=1000)
        sector.set_object(
            MapObjectState(
                object_id="oil-1",
                layer_id=SURFACE_LAYER_ID,
                coord_x=0,
                coord_y=0,
                object_type="oil_field",
            )
        )
        world = _make_world([sector], seed=candidate)
        execute_tile_growth(world, [1])
        if sector.get_object(OffsetCoord(0, 0)) is None:
            deplete_seed = candidate
            assert sector.funds == 1000
            break
    assert deplete_seed is not None

    # 誘致時の都市成長と森成長
    sector2 = _make_sector(1, width=2, height=2, default_terrain="plains", food=1000)
    sector2.attraction_active_this_turn = True
    sector2.set_object(
        MapObjectState(
            object_id="city-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=19900,
        )
    )
    sector2.set_object(
        MapObjectState(
            object_id="woods-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="woods",
            scale=19950,
        )
    )
    world2 = _make_world([sector2], seed=3)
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
        sector = _make_sector(1, width=4, height=1, default_terrain="plains", food=1000)
        sector.set_object(
            MapObjectState(
                object_id="farm-0",
                layer_id=SURFACE_LAYER_ID,
                coord_x=0,
                coord_y=0,
                object_type="farm",
                scale=10000,
            )
        )
        world = _make_world([sector], seed=seed)
        execute_tile_growth(world, [1])
        assert sector.get_object(OffsetCoord(2, 0)) is None
        assert sector.get_object(OffsetCoord(3, 0)) is None


def test_turn_settlement_converts_excess_food_before_capping_funds_and_recalculates() -> None:
    """食料超過換金が資金上限切り捨て前に行われ、ステータスが再集計されることを確認する。"""
    sector = _make_sector(1, width=3, height=2, default_terrain="plains", funds=9995, food=1005900)
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    sector.set_terrain(OffsetCoord(1, 0), "shallow")
    sector.set_object(
        MapObjectState(
            object_id="t1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=2,
            coord_y=0,
            object_type="town",
            scale=15000,
        )
    )
    sector.set_object(
        MapObjectState(
            object_id="f1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=1,
            object_type="farm",
            scale=10000,
        )
    )
    sector.set_object(
        MapObjectState(
            object_id="fac1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=1,
            object_type="factory",
            scale=3000,
        )
    )
    world = _make_world([sector])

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
    s1 = _make_sector(1, population=5000)
    s1.rank = 3
    s2 = _make_sector(2, population=10000)
    s2.rank = 1
    s3 = _make_sector(3, population=5000)
    s3.rank = 2
    s4 = _make_sector(4, population=5000)
    s4.rank = 3
    world = _make_world([s1, s2, s3, s4])

    execute_ranking_closing(world, [1, 2, 3, 4])

    assert s2.rank == 1
    assert s3.rank == 2
    assert s1.rank == 3
    assert s4.rank == 4


def test_income_and_consumption_truncates_fractions_and_does_not_cap() -> None:
    """収支処理の端数切り捨て・人口上限および上限切り捨て非実施を確認する。"""
    sector = _make_sector(
        1,
        population=12550,
        funds=9990,
        food=999000,
        farm=10099,
        factory=2000,
        mine=1500,
    )
    world = _make_world([sector])

    execute_income_and_consumption(world, [1])

    # 食料生産: min(12550, 10099) -> 10000 トン
    # 資金収入: min(12550 - 10099 = 2451, 3500) -> 2451 // 1000 = +2 億
    # 食料消費: 12550 * 20 // 100 = 2510 トン
    # 結果: food = 999000 + 10000 - 2510 = 1006490 (上限未切り捨て), funds = 9992
    assert sector.food == 1006490
    assert sector.funds == 9992


def test_full_turn_pipeline_and_extension_hooks_execute_in_unified_order() -> None:
    """統一パイプライン順と拡張差し込みフックが正しく実行されることを確認する。"""
    sector = _make_sector(1, width=3, height=3, default_terrain="plains", funds=500, food=5000)
    sector.set_object(
        MapObjectState(
            object_id="town-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="town",
            scale=2000,
        )
    )
    sector.recalculate_stats()
    sector.reservations = [
        ReservationState(
            command_uid="build-farm",
            command_code="FARM",
            coord_x=1,
            coord_y=0,
            params=None,
            summary_text=None,
            estimated_turn=1,
            estimated_funds_delta=-20,
        )
    ]
    world = _make_world([sector], seed=1)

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
