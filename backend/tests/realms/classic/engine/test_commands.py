import random
from collections.abc import Mapping
from datetime import UTC, datetime

import pytest

from app.core.hex import OffsetCoord
from app.realms.classic.config import (
    BURIED_TREASURE_PERMILLE,
    EXCAVATION_OIL_PERMILLE_PER_UNIT,
    FACTORY_INITIAL_SCALE,
    FACTORY_MAX_SCALE,
    FACTORY_UPGRADE_STEP,
    FARM_INITIAL_SCALE,
    FARM_MAX_SCALE,
    FARM_UPGRADE_STEP,
    MINE_INITIAL_SCALE,
    MINE_MAX_SCALE,
    MINE_UPGRADE_STEP,
    PROBABILITY_DENOMINATOR,
    SURFACE_LAYER_ID,
    WOODS_INITIAL_SCALE,
)
from app.realms.classic.engine.commands import (
    CheckReason,
    CommandExecContext,
    evaluate_command,
    execute_command,
    get_command_spec,
)
from app.realms.classic.engine.state import (
    ClassicWorldState,
    MapObjectState,
    ReservationState,
    SectorState,
    TerrainCellState,
)
from app.realms.classic.masters.cache import CachedCommandMaster
from app.realms.classic.masters.definitions import COMMAND_MASTERS


def _build_world(
    *,
    width: int = 6,
    height: int = 6,
    is_torus: bool = False,
    default_terrain: str = "plains",
    funds: int = 5000,
    food: int = 50000,
    seed: int = 42,
) -> tuple[ClassicWorldState, SectorState]:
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
    terrain_grid = [
        [TerrainCellState(type=default_terrain) for _ in range(width)] for _ in range(height)
    ]
    sector = SectorState(
        sector_id=1,
        map_width=width,
        map_height=height,
        is_torus=is_torus,
        rank=1,
        population=0,
        funds=funds,
        food=food,
        area=0,
        farm=0,
        factory=0,
        mine=0,
        unemployed=0,
        terrain_grid=terrain_grid,
    )
    now = datetime(2026, 12, 6, 0, 0, tzinfo=UTC)
    world = ClassicWorldState(
        global_turn=1,
        next_turn_at=now,
        now=now,
        sectors={1: sector},
        command_masters=command_masters,
        rng=random.Random(seed),
    )
    return world, sector


def _make_context(
    world: ClassicWorldState,
    sector: SectorState,
    command_code: str,
    coord: OffsetCoord | None = None,
    params: Mapping[str, bool | int | float | str] | None = None,
) -> CommandExecContext:
    master = world.command_masters[command_code]
    reservation = ReservationState(
        command_uid=f"uid-{command_code}",
        command_code=command_code,
        coord_x=coord.x if coord is not None else None,
        coord_y=coord.y if coord is not None else None,
        params=dict(params) if params is not None else None,
        summary_text=None,
        estimated_turn=1,
        estimated_funds_delta=-master.cost,
    )
    return CommandExecContext(
        world=world,
        sector=sector,
        reservation=reservation,
        coord=coord,
        cost=master.cost,
    )


def _find_seed_for_roll(max_permille: int, *, should_hit: bool) -> int:
    for candidate_seed in range(10000):
        rng = random.Random(candidate_seed)
        roll = rng.randint(1, PROBABILITY_DENOMINATOR)
        if should_hit and roll <= max_permille:
            return candidate_seed
        if not should_hit and roll > max_permille:
            return candidate_seed
    raise AssertionError("適切なテスト用乱数シードが見つかりませんでした")


def test_leveling_and_leveling_fast_clear_object_and_impact_mark() -> None:
    """整地・地ならしが対象オブジェクト撤去と平地化（着弾痕解除）を行うことを確認する。"""
    world, sector = _build_world(
        funds=1000,
        seed=_find_seed_for_roll(BURIED_TREASURE_PERMILLE, should_hit=False),
    )
    coord = OffsetCoord(x=1, y=1)
    sector.set_terrain(coord, "wasteland", has_impact_mark=True)
    sector.set_object(
        MapObjectState(
            object_id="town-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=1,
            object_type="town",
            scale=500,
        )
    )

    spec = get_command_spec("LEVELING")
    assert spec is not None
    ctx = _make_context(world, sector, "LEVELING", coord)
    assert evaluate_command(spec, ctx).ok is True

    execute_command(spec, ctx)
    assert sector.funds == 995
    assert sector.get_terrain(coord) == TerrainCellState(type="plains", has_impact_mark=False)
    assert sector.get_object(coord) is None

    # 地ならしも同様に動作し埋蔵金は発生しない
    coord2 = OffsetCoord(x=2, y=2)
    sector.set_terrain(coord2, "wasteland", has_impact_mark=True)
    fast_spec = get_command_spec("LEVELING_FAST")
    assert fast_spec is not None
    fast_ctx = _make_context(world, sector, "LEVELING_FAST", coord2)
    assert evaluate_command(fast_spec, fast_ctx).ok is True
    execute_command(fast_spec, fast_ctx)
    assert sector.funds == 895
    assert sector.get_terrain(coord2) == TerrainCellState(type="plains", has_impact_mark=False)


def test_leveling_buried_treasure_triggers_with_deterministic_seed() -> None:
    """整地で 1%（10/1000）埋蔵金が固定シードにより決定論的に発生することを確認する。"""
    hit_seed = _find_seed_for_roll(BURIED_TREASURE_PERMILLE, should_hit=True)
    world, sector = _build_world(funds=100, seed=hit_seed)
    coord = OffsetCoord(x=0, y=0)
    sector.set_terrain(coord, "wasteland")

    spec = get_command_spec("LEVELING")
    assert spec is not None
    ctx = _make_context(world, sector, "LEVELING", coord)
    execute_command(spec, ctx)

    expected_rng = random.Random(hit_seed)
    expected_rng.randint(1, PROBABILITY_DENOMINATOR)
    expected_bonus = expected_rng.randint(100, 1000)
    assert sector.funds == 100 - 5 + expected_bonus


def test_reclaim_sea_to_shallow_does_not_trigger_shallow_law() -> None:
    """海から浅瀬への埋め立てでは浅瀬の法則が発動せず、油田は撤去されることを確認する。"""
    world, sector = _build_world(default_terrain="sea", funds=1000)
    coord = OffsetCoord(x=2, y=2)
    sector.set_object(
        MapObjectState(
            object_id="oil-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=2,
            coord_y=2,
            object_type="oil_field",
        )
    )

    spec = get_command_spec("RECLAIM")
    assert spec is not None
    ctx = _make_context(world, sector, "RECLAIM", coord)
    assert evaluate_command(spec, ctx).ok is True
    execute_command(spec, ctx)

    assert sector.funds == 850
    assert sector.get_terrain(coord).type == "shallow"
    assert sector.get_object(coord) is None
    assert sector.get_terrain(OffsetCoord(x=1, y=2)).type == "sea"


@pytest.mark.parametrize("is_torus", [False, True])
def test_reclaim_shallow_triggers_shallow_law_when_sea_neighbors_at_most_three(
    is_torus: bool,
) -> None:
    """浅瀬の荒地化時に周囲の海系が 3 マス以下なら周囲の海を浅瀬化することを確認する。"""
    world, sector = _build_world(width=6, height=6, is_torus=is_torus, default_terrain="plains")
    center = OffsetCoord(x=0, y=0) if is_torus else OffsetCoord(x=2, y=2)
    sector.set_terrain(center, "shallow")

    if is_torus:
        # トーラス上で (0,0) に隣接する (5,0) と (0,5) を海にし、内 1 マスへ油田を配置
        sea_1 = OffsetCoord(x=5, y=0)
        sea_2 = OffsetCoord(x=0, y=5)
    else:
        sea_1 = OffsetCoord(x=1, y=2)
        sea_2 = OffsetCoord(x=3, y=2)

    sector.set_terrain(sea_1, "sea")
    sector.set_terrain(sea_2, "sea")
    sector.set_object(
        MapObjectState(
            object_id="oil-neighbor",
            layer_id=SURFACE_LAYER_ID,
            coord_x=sea_1.x,
            coord_y=sea_1.y,
            object_type="oil_field",
        )
    )

    spec = get_command_spec("RECLAIM")
    assert spec is not None
    ctx = _make_context(world, sector, "RECLAIM", center)
    execute_command(spec, ctx)

    assert sector.get_terrain(center).type == "wasteland"
    assert sector.get_terrain(sea_1).type == "shallow"
    assert sector.get_terrain(sea_2).type == "shallow"
    assert sector.get_object(sea_1) is None


def test_excavation_four_terrain_branches_and_oil_field_uniqueness() -> None:
    """掘削の 4 地形分岐・scale 解釈・海底油田出現および重複出現しないことを確認する。"""
    hit_seed = _find_seed_for_roll(5 * EXCAVATION_OIL_PERMILLE_PER_UNIT, should_hit=True)
    world, sector = _build_world(funds=5000, seed=hit_seed)

    # 山 -> 荒地（採掘場撤去）
    mountain_coord = OffsetCoord(x=0, y=0)
    sector.set_terrain(mountain_coord, "mountain")
    sector.set_object(
        MapObjectState(
            object_id="mine-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="mine",
            scale=5000,
        )
    )
    spec = get_command_spec("EXCAVATION")
    assert spec is not None

    execute_command(spec, _make_context(world, sector, "EXCAVATION", mountain_coord))
    assert sector.funds == 4800
    assert sector.get_terrain(mountain_coord).type == "wasteland"
    assert sector.get_object(mountain_coord) is None

    # 荒地/平地 -> 浅瀬（町撤去）
    plains_coord = OffsetCoord(x=1, y=0)
    sector.set_terrain(plains_coord, "plains")
    sector.set_object(
        MapObjectState(
            object_id="town-1",
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="town",
            scale=1000,
        )
    )
    execute_command(spec, _make_context(world, sector, "EXCAVATION", plains_coord))
    assert sector.funds == 4600
    assert sector.get_terrain(plains_coord).type == "shallow"
    assert sector.get_object(plains_coord) is None

    # 浅瀬 -> 海
    shallow_coord = OffsetCoord(x=2, y=0)
    sector.set_terrain(shallow_coord, "shallow")
    execute_command(spec, _make_context(world, sector, "EXCAVATION", shallow_coord))
    assert sector.funds == 4400
    assert sector.get_terrain(shallow_coord).type == "sea"

    # 海 -> scale=1000 (数量5=5%) で油田出現、既存油田がある場合は重複しない
    sea_coord = OffsetCoord(x=3, y=0)
    sector.set_terrain(sea_coord, "sea")
    sea_ctx = _make_context(world, sector, "EXCAVATION", sea_coord, params={"scale": 1000})
    assert evaluate_command(spec, sea_ctx).ok is True
    execute_command(spec, sea_ctx)
    assert sector.funds == 3400
    oil_obj = sector.get_object(sea_coord)
    assert oil_obj is not None
    assert oil_obj.object_type == "oil_field"
    oil_id = oil_obj.object_id

    # 既に油田があるマスでは上書き重複しない
    execute_command(
        spec, _make_context(world, sector, "EXCAVATION", sea_coord, params={"scale": 200})
    )
    assert sector.get_object(sea_coord) is not None
    assert sector.get_object(sea_coord) == oil_obj
    assert oil_obj.object_id == oil_id

    # 掘削に固定の上限はないため、200 の倍数であれば 20000 以上もパラメータ上は有効
    sector.funds = 25000
    large_scale_ctx = _make_context(world, sector, "EXCAVATION", sea_coord, params={"scale": 20000})
    assert evaluate_command(spec, large_scale_ctx).ok is True


def test_forest_farm_factory_mine_creation_upgrade_and_max_limit() -> None:
    """植林・農場・工場・採掘場の新規作成、増築、上限到達エラーを確認する。"""
    world, sector = _build_world(funds=5000)

    # 植林
    woods_coord = OffsetCoord(x=0, y=0)
    forest = get_command_spec("FOREST")
    assert forest is not None
    execute_command(forest, _make_context(world, sector, "FOREST", woods_coord))
    woods_obj = sector.get_object(woods_coord)
    assert woods_obj is not None
    assert woods_obj.object_type == "woods"
    assert woods_obj.scale == WOODS_INITIAL_SCALE
    assert (
        evaluate_command(forest, _make_context(world, sector, "FOREST", woods_coord)).reason
        == CheckReason.INVALID_OBJECT
    )

    # 農場・工場・採掘場
    facility_cases = [
        (
            "FARM",
            OffsetCoord(x=1, y=0),
            "plains",
            FARM_INITIAL_SCALE,
            FARM_UPGRADE_STEP,
            FARM_MAX_SCALE,
        ),
        (
            "FACTORY",
            OffsetCoord(x=2, y=0),
            "plains",
            FACTORY_INITIAL_SCALE,
            FACTORY_UPGRADE_STEP,
            FACTORY_MAX_SCALE,
        ),
        (
            "MINE",
            OffsetCoord(x=3, y=0),
            "mountain",
            MINE_INITIAL_SCALE,
            MINE_UPGRADE_STEP,
            MINE_MAX_SCALE,
        ),
    ]
    for code, coord, terrain, init_scale, step, max_scale in facility_cases:
        sector.set_terrain(coord, terrain)
        spec = get_command_spec(code)
        assert spec is not None

        execute_command(spec, _make_context(world, sector, code, coord))
        obj = sector.get_object(coord)
        assert obj is not None
        assert obj.scale == init_scale

        execute_command(spec, _make_context(world, sector, code, coord))
        assert obj.scale == init_scale + step

        obj.scale = max_scale
        res = evaluate_command(spec, _make_context(world, sector, code, coord))
        assert res.ok is False
        assert res.reason == CheckReason.MAX_SCALE_REACHED


def test_recruit_and_export_food_and_validation_errors() -> None:
    """誘致活動・食料輸出および各種実行前チェック NG 理由コードを確認する。"""
    world, sector = _build_world(funds=2000, food=30000)

    # 誘致活動
    recruit = get_command_spec("RECRUIT")
    assert recruit is not None
    execute_command(recruit, _make_context(world, sector, "RECRUIT"))
    assert sector.funds == 1000
    assert sector.attraction_active_this_turn is True

    # 食料輸出
    export_spec = get_command_spec("EXPORT_FOOD")
    assert export_spec is not None
    export_ctx = _make_context(world, sector, "EXPORT_FOOD", params={"exportAmount": 20000})
    assert evaluate_command(export_spec, export_ctx).ok is True
    execute_command(export_spec, export_ctx)
    assert sector.food == 10000
    assert sector.funds == 1020

    # 食料不足
    shortage_ctx = _make_context(world, sector, "EXPORT_FOOD", params={"exportAmount": 20000})
    shortage_res = evaluate_command(export_spec, shortage_ctx)
    assert shortage_res.ok is False
    assert shortage_res.reason == CheckReason.INSUFFICIENT_FOOD

    # 不正パラメータ（bool / 単位外 / 範囲外）
    for invalid_params in (
        None,
        {},
        {"exportAmount": True},
        {"exportAmount": 5000},
        {"exportAmount": 1000000},
    ):
        bad_ctx = _make_context(world, sector, "EXPORT_FOOD", params=invalid_params)
        bad_res = evaluate_command(export_spec, bad_ctx)
        assert bad_res.ok is False
        assert bad_res.reason == CheckReason.INVALID_PARAMS

    # 掘削パラメータ不正
    excavation = get_command_spec("EXCAVATION")
    assert excavation is not None
    for invalid_scale in ({"scale": True}, {"scale": 100}, {"scale": 0}, {"scale": 250}):
        bad_ex = _make_context(world, sector, "EXCAVATION", OffsetCoord(0, 0), params=invalid_scale)
        res = evaluate_command(excavation, bad_ex)
        assert res.ok is False
        assert res.reason == CheckReason.INVALID_PARAMS

    # 資金不足
    sector.funds = 0
    low_funds = evaluate_command(recruit, _make_context(world, sector, "RECRUIT"))
    assert low_funds.ok is False
    assert low_funds.reason == CheckReason.INSUFFICIENT_FUNDS

    # 地形不一致
    sector.funds = 1000
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    farm = get_command_spec("FARM")
    assert farm is not None
    bad_terrain = evaluate_command(farm, _make_context(world, sector, "FARM", OffsetCoord(0, 0)))
    assert bad_terrain.ok is False
    assert bad_terrain.reason == CheckReason.INVALID_TERRAIN

    # 座標欠損・範囲外
    missing_coord = evaluate_command(farm, _make_context(world, sector, "FARM", None))
    assert missing_coord.ok is False
    assert missing_coord.reason == CheckReason.INVALID_PARAMS

    out_of_range = evaluate_command(farm, _make_context(world, sector, "FARM", OffsetCoord(99, 0)))
    assert out_of_range.ok is False
    assert out_of_range.reason == CheckReason.INVALID_PARAMS

    # 未対応コマンド
    missile = get_command_spec("MISSILE_NORMAL")
    assert missile is not None
    unsupported = evaluate_command(
        missile, _make_context(world, sector, "MISSILE_NORMAL", OffsetCoord(0, 0))
    )
    assert unsupported.ok is False
    assert unsupported.reason == CheckReason.UNSUPPORTED_COMMAND
