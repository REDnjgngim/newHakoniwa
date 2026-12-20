import random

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
    COMMAND_SPECS,
    CheckReason,
    evaluate_command,
    execute_command,
    get_command_spec,
)
from app.realms.classic.engine.stages import execute_commands_stage
from app.realms.classic.engine.state import (
    MapObjectState,
    TerrainCellState,
)
from app.realms.classic.logs.events import (
    ClassicEventType,
    ObjectChangeAction,
    ObjectChangeCause,
    ResourceChangeCause,
    ResourceType,
    TerrainChangeCause,
)
from app.realms.classic.masters.definitions import COMMAND_MASTERS
from tests.realms.classic.engine.factories import (
    find_seed_for_roll,
    make_command_context,
    make_reservation,
    make_sector,
    make_world,
)


def test_command_masters_and_specs_are_consistent() -> None:
    """COMMAND_MASTERS と COMMAND_SPECS の定義集合および座標要否フラグが一致することを確認する。"""
    master_codes = {row["command_code"] for row in COMMAND_MASTERS}
    assert master_codes == set(COMMAND_SPECS.keys())

    for row in COMMAND_MASTERS:
        spec = COMMAND_SPECS[row["command_code"]]
        assert row["has_coordinate"] == spec.requires_coordinate


def test_leveling_and_leveling_fast_clear_object_and_impact_mark() -> None:
    """整地・地ならしが対象オブジェクト撤去と平地化（着弾痕解除）を行うことを確認する。"""
    sector = make_sector(width=6, height=6, funds=1000, food=50000, area=0)
    world = make_world(
        [sector],
        global_turn=1,
        seed=find_seed_for_roll(BURIED_TREASURE_PERMILLE, should_hit=False),
    )
    coord = OffsetCoord(x=1, y=1)
    sector.set_terrain(coord, "wasteland", has_impact_mark=True)
    sector.set_object(
        MapObjectState(
            object_id=1,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=1,
            object_type="town",
            scale=500,
        )
    )

    spec = get_command_spec("LEVELING")
    assert spec is not None
    ctx = make_command_context(world, sector, "LEVELING", coord)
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
    fast_ctx = make_command_context(world, sector, "LEVELING_FAST", coord2)
    assert evaluate_command(fast_spec, fast_ctx).ok is True
    execute_command(fast_spec, fast_ctx)
    assert sector.funds == 895
    assert sector.get_terrain(coord2) == TerrainCellState(type="plains", has_impact_mark=False)


def test_leveling_buried_treasure_triggers_with_deterministic_seed() -> None:
    """整地で 1%（10/1000）埋蔵金が固定シードにより決定論的に発生することを確認する。"""
    hit_seed = find_seed_for_roll(BURIED_TREASURE_PERMILLE, should_hit=True)
    sector = make_sector(width=6, height=6, funds=100, food=50000, area=0)
    world = make_world([sector], global_turn=1, seed=hit_seed)
    coord = OffsetCoord(x=0, y=0)
    sector.set_terrain(coord, "wasteland")

    spec = get_command_spec("LEVELING")
    assert spec is not None
    ctx = make_command_context(world, sector, "LEVELING", coord)
    execute_command(spec, ctx)

    expected_rng = random.Random(hit_seed)
    expected_rng.randint(1, PROBABILITY_DENOMINATOR)
    expected_bonus = expected_rng.randint(100, 1000)
    assert sector.funds == 100 - 5 + expected_bonus


def test_reclaim_sea_to_shallow_does_not_trigger_shallow_law() -> None:
    """海から浅瀬への埋め立てでは浅瀬の法則が発動せず、油田は撤去されることを確認する。"""
    sector = make_sector(width=6, height=6, default_terrain="sea", funds=1000, food=50000, area=0)
    world = make_world([sector], global_turn=1, seed=42)
    coord = OffsetCoord(x=2, y=2)
    sector.set_object(
        MapObjectState(
            object_id=2,
            layer_id=SURFACE_LAYER_ID,
            coord_x=2,
            coord_y=2,
            object_type="oil_field",
        )
    )

    spec = get_command_spec("RECLAIM")
    assert spec is not None
    ctx = make_command_context(world, sector, "RECLAIM", coord)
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
    sector = make_sector(
        width=6,
        height=6,
        is_torus=is_torus,
        default_terrain="plains",
        funds=5000,
        food=50000,
        area=0,
    )
    world = make_world([sector], global_turn=1, seed=42)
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
            object_id=3,
            layer_id=SURFACE_LAYER_ID,
            coord_x=sea_1.x,
            coord_y=sea_1.y,
            object_type="oil_field",
        )
    )

    spec = get_command_spec("RECLAIM")
    assert spec is not None
    ctx = make_command_context(world, sector, "RECLAIM", center)
    execute_command(spec, ctx)

    assert sector.get_terrain(center).type == "wasteland"
    assert sector.get_terrain(sea_1).type == "shallow"
    assert sector.get_terrain(sea_2).type == "shallow"
    assert sector.get_object(sea_1) is None


def test_excavation_four_terrain_branches_and_oil_field_uniqueness() -> None:
    """掘削の 4 地形分岐・scale 解釈・海底油田出現および重複出現しないことを確認する。"""
    hit_seed = find_seed_for_roll(5 * EXCAVATION_OIL_PERMILLE_PER_UNIT, should_hit=True)
    sector = make_sector(width=6, height=6, funds=5000, food=50000, area=0)
    world = make_world([sector], global_turn=1, seed=hit_seed)

    # 山 -> 荒地（採掘場撤去）
    mountain_coord = OffsetCoord(x=0, y=0)
    sector.set_terrain(mountain_coord, "mountain")
    sector.set_object(
        MapObjectState(
            object_id=4,
            layer_id=SURFACE_LAYER_ID,
            coord_x=0,
            coord_y=0,
            object_type="mine",
            scale=5000,
        )
    )
    spec = get_command_spec("EXCAVATION")
    assert spec is not None

    execute_command(spec, make_command_context(world, sector, "EXCAVATION", mountain_coord))
    assert sector.funds == 4800
    assert sector.get_terrain(mountain_coord).type == "wasteland"
    assert sector.get_object(mountain_coord) is None

    # 荒地/平地 -> 浅瀬（町撤去）
    plains_coord = OffsetCoord(x=1, y=0)
    sector.set_terrain(plains_coord, "plains")
    sector.set_object(
        MapObjectState(
            object_id=5,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="town",
            scale=1000,
        )
    )
    execute_command(spec, make_command_context(world, sector, "EXCAVATION", plains_coord))
    assert sector.funds == 4600
    assert sector.get_terrain(plains_coord).type == "shallow"
    assert sector.get_object(plains_coord) is None

    # 浅瀬 -> 海
    shallow_coord = OffsetCoord(x=2, y=0)
    sector.set_terrain(shallow_coord, "shallow")
    execute_command(spec, make_command_context(world, sector, "EXCAVATION", shallow_coord))
    assert sector.funds == 4400
    assert sector.get_terrain(shallow_coord).type == "sea"

    # 海 -> scale=1000 (数量5=5%) で油田出現、既存油田がある場合は重複しない
    sea_coord = OffsetCoord(x=3, y=0)
    sector.set_terrain(sea_coord, "sea")
    sea_ctx = make_command_context(world, sector, "EXCAVATION", sea_coord, params={"scale": 1000})
    assert evaluate_command(spec, sea_ctx).ok is True
    execute_command(spec, sea_ctx)
    assert sector.funds == 3400
    oil_obj = sector.get_object(sea_coord)
    assert oil_obj is not None
    assert oil_obj.object_type == "oil_field"
    oil_id = oil_obj.object_id

    # 既に油田があるマスでは評価時に拒否され、直接実行しても上書き重複しない
    existing_oil_eval = evaluate_command(
        spec, make_command_context(world, sector, "EXCAVATION", sea_coord, params={"scale": 200})
    )
    assert existing_oil_eval.ok is False
    assert existing_oil_eval.reason == CheckReason.INVALID_OBJECT
    execute_command(
        spec, make_command_context(world, sector, "EXCAVATION", sea_coord, params={"scale": 200})
    )
    assert sector.get_object(sea_coord) is not None
    assert sector.get_object(sea_coord) == oil_obj
    assert oil_obj.object_id == oil_id

    # 掘削に固定の上限はないため、油田のない海マスで 200 の倍数であれば 20000 以上も有効
    empty_sea_coord = OffsetCoord(x=4, y=0)
    sector.set_terrain(empty_sea_coord, "sea")
    sector.funds = 25000
    large_scale_ctx = make_command_context(
        world, sector, "EXCAVATION", empty_sea_coord, params={"scale": 20000}
    )
    assert evaluate_command(spec, large_scale_ctx).ok is True


def test_forest_farm_factory_mine_creation_upgrade_and_max_limit() -> None:
    """植林・農場・工場・採掘場の新規作成、増築、上限到達エラーを確認する。"""
    sector = make_sector(width=6, height=6, funds=5000, food=50000, area=0)
    world = make_world([sector], global_turn=1, seed=42)

    # 植林
    woods_coord = OffsetCoord(x=0, y=0)
    forest = get_command_spec("FOREST")
    assert forest is not None
    execute_command(forest, make_command_context(world, sector, "FOREST", woods_coord))
    woods_obj = sector.get_object(woods_coord)
    assert woods_obj is not None
    assert woods_obj.object_type == "woods"
    assert woods_obj.scale == WOODS_INITIAL_SCALE
    assert (
        evaluate_command(forest, make_command_context(world, sector, "FOREST", woods_coord)).reason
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

        execute_command(spec, make_command_context(world, sector, code, coord))
        obj = sector.get_object(coord)
        assert obj is not None
        assert obj.scale == init_scale

        execute_command(spec, make_command_context(world, sector, code, coord))
        assert obj.scale == init_scale + step

        obj.scale = max_scale
        res = evaluate_command(spec, make_command_context(world, sector, code, coord))
        assert res.ok is False
        assert res.reason == CheckReason.MAX_SCALE_REACHED


def test_recruit_and_export_food_and_validation_errors() -> None:
    """誘致活動・食料輸出および各種実行前チェック NG 理由コードを確認する。"""
    sector = make_sector(width=6, height=6, funds=2000, food=30000, area=0)
    world = make_world([sector], global_turn=1, seed=42)

    # 誘致活動
    recruit = get_command_spec("RECRUIT")
    assert recruit is not None
    execute_command(recruit, make_command_context(world, sector, "RECRUIT"))
    assert sector.funds == 1000
    assert sector.attraction_active_this_turn is True

    # 食料輸出
    export_spec = get_command_spec("EXPORT_FOOD")
    assert export_spec is not None
    export_ctx = make_command_context(world, sector, "EXPORT_FOOD", params={"exportAmount": 20000})
    assert evaluate_command(export_spec, export_ctx).ok is True
    execute_command(export_spec, export_ctx)
    assert sector.food == 10000
    assert sector.funds == 1020

    # 食料不足
    shortage_ctx = make_command_context(
        world, sector, "EXPORT_FOOD", params={"exportAmount": 20000}
    )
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
        bad_ctx = make_command_context(world, sector, "EXPORT_FOOD", params=invalid_params)
        bad_res = evaluate_command(export_spec, bad_ctx)
        assert bad_res.ok is False
        assert bad_res.reason == CheckReason.INVALID_PARAMS

    # 掘削パラメータ不正
    excavation = get_command_spec("EXCAVATION")
    assert excavation is not None
    for invalid_scale in ({"scale": True}, {"scale": 100}, {"scale": 0}, {"scale": 250}):
        bad_ex = make_command_context(
            world, sector, "EXCAVATION", OffsetCoord(0, 0), params=invalid_scale
        )
        res = evaluate_command(excavation, bad_ex)
        assert res.ok is False
        assert res.reason == CheckReason.INVALID_PARAMS

    # 資金不足
    sector.funds = 0
    low_funds = evaluate_command(recruit, make_command_context(world, sector, "RECRUIT"))
    assert low_funds.ok is False
    assert low_funds.reason == CheckReason.INSUFFICIENT_FUNDS

    # 地形不一致
    sector.funds = 1000
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    farm = get_command_spec("FARM")
    assert farm is not None
    bad_terrain = evaluate_command(
        farm, make_command_context(world, sector, "FARM", OffsetCoord(0, 0))
    )
    assert bad_terrain.ok is False
    assert bad_terrain.reason == CheckReason.INVALID_TERRAIN

    # 座標欠損・範囲外
    missing_coord = evaluate_command(farm, make_command_context(world, sector, "FARM", None))
    assert missing_coord.ok is False
    assert missing_coord.reason == CheckReason.INVALID_PARAMS

    out_of_range = evaluate_command(
        farm, make_command_context(world, sector, "FARM", OffsetCoord(99, 0))
    )
    assert out_of_range.ok is False
    assert out_of_range.reason == CheckReason.INVALID_PARAMS

    # 未対応コマンド
    missile = get_command_spec("MISSILE_NORMAL")
    assert missile is not None
    unsupported = evaluate_command(
        missile, make_command_context(world, sector, "MISSILE_NORMAL", OffsetCoord(0, 0))
    )
    assert unsupported.ok is False
    assert unsupported.reason == CheckReason.UNSUPPORTED_COMMAND


def test_command_events_for_all_ten_domestic_commands_and_bundled_effects() -> None:
    """内政 10 コマンドのカテゴリ別分解イベントと同一 action_id 結束を確認する。"""
    # 1a. 整地（埋蔵金あり）= command_execute -> terrain_change -> resource_change
    treasure_seed = find_seed_for_roll(BURIED_TREASURE_PERMILLE, should_hit=True)
    sector = make_sector(width=6, height=6, funds=5000, food=50000, area=0, name="イベント島")
    world = make_world([sector], global_turn=1, seed=treasure_seed)
    c_level = OffsetCoord(0, 0)
    sector.set_terrain(c_level, "wasteland")
    sector.reservations = [make_reservation("r-level", "LEVELING", c_level)]
    execute_commands_stage(world, [sector.sector_id])
    level_drafts = world.events.drafts
    assert [d.event_type for d in level_drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.TERRAIN_CHANGE,
        ClassicEventType.RESOURCE_CHANGE,
    ]
    assert len({d.action_id for d in level_drafts}) == 1
    assert level_drafts[0].metadata["command_code"] == "LEVELING"
    assert level_drafts[0].metadata["coord"] == {"x": 0, "y": 0}
    assert level_drafts[1].metadata["before_terrain"] == "wasteland"
    assert level_drafts[1].metadata["after_terrain"] == "plains"
    assert level_drafts[1].metadata["cause"] == TerrainChangeCause.COMMAND
    assert level_drafts[1].metadata["command_code"] == "LEVELING"
    assert level_drafts[2].metadata["resource_type"] == ResourceType.FUNDS
    assert level_drafts[2].metadata["cause"] == ResourceChangeCause.BURIED_TREASURE
    assert level_drafts[2].metadata["command_code"] == "LEVELING"
    assert level_drafts[2].metadata["coord"] == {"x": 0, "y": 0}
    world.events.clear()

    # 1b. 整地（オブジェクト撤去＋地形変化）
    c_level_obj = OffsetCoord(3, 3)
    sector.set_terrain(c_level_obj, "wasteland", has_impact_mark=True)
    sector.set_object(
        MapObjectState(
            object_id=6,
            layer_id=SURFACE_LAYER_ID,
            coord_x=3,
            coord_y=3,
            object_type="town",
            scale=500,
        )
    )
    sector.reservations = [make_reservation("r-level-obj", "LEVELING", c_level_obj)]
    execute_commands_stage(world, [sector.sector_id])
    obj_level_drafts = world.events.drafts
    assert [d.event_type for d in obj_level_drafts[:3]] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.OBJECT_CHANGE,
        ClassicEventType.TERRAIN_CHANGE,
    ]
    assert len({d.action_id for d in obj_level_drafts}) == 1
    assert obj_level_drafts[1].metadata["object_id"] == 6
    assert obj_level_drafts[1].metadata["object_type"] == "town"
    assert obj_level_drafts[1].metadata["action"] == ObjectChangeAction.REMOVED
    assert obj_level_drafts[1].metadata["cause"] == ObjectChangeCause.COMMAND
    assert obj_level_drafts[1].metadata["before_scale"] == 500
    assert obj_level_drafts[2].metadata["before_terrain"] == "wasteland"
    assert obj_level_drafts[2].metadata["after_terrain"] == "plains"
    world.events.clear()

    # 2. 地ならし（LEVELING_FAST）
    c_fast = OffsetCoord(1, 0)
    sector.set_terrain(c_fast, "wasteland")
    sector.reservations = [make_reservation("r-fast", "LEVELING_FAST", c_fast)]
    execute_commands_stage(world, [sector.sector_id])
    fast_drafts = world.events.drafts
    assert [d.event_type for d in fast_drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.TERRAIN_CHANGE,
    ]
    assert fast_drafts[0].action_id == fast_drafts[1].action_id
    assert fast_drafts[0].metadata["command_code"] == "LEVELING_FAST"
    world.events.clear()

    # 3. 埋め立て（中心油田撤去＋地形変化＋浅瀬の法則＋周囲油田撤去が同一 action_id）
    c_reclaim = OffsetCoord(2, 2)
    c_sea_neighbor = OffsetCoord(1, 2)
    sector.set_terrain(c_reclaim, "shallow")
    sector.set_terrain(c_sea_neighbor, "sea")
    sector.set_object(
        MapObjectState(
            object_id=7,
            layer_id=SURFACE_LAYER_ID,
            coord_x=2,
            coord_y=2,
            object_type="oil_field",
        )
    )
    sector.set_object(
        MapObjectState(
            object_id=8,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=2,
            object_type="oil_field",
        )
    )
    sector.reservations = [make_reservation("r-reclaim", "RECLAIM", c_reclaim)]
    execute_commands_stage(world, [sector.sector_id])
    reclaim_drafts = world.events.drafts
    assert [d.event_type for d in reclaim_drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.OBJECT_CHANGE,
        ClassicEventType.TERRAIN_CHANGE,
        ClassicEventType.OBJECT_CHANGE,
        ClassicEventType.TERRAIN_CHANGE,
    ]
    assert len({d.action_id for d in reclaim_drafts}) == 1
    assert reclaim_drafts[1].metadata["object_id"] == 7
    assert reclaim_drafts[1].metadata["action"] == ObjectChangeAction.REMOVED
    assert reclaim_drafts[1].metadata["cause"] == ObjectChangeCause.COMMAND
    assert reclaim_drafts[2].metadata["before_terrain"] == "shallow"
    assert reclaim_drafts[2].metadata["after_terrain"] == "wasteland"
    assert reclaim_drafts[3].metadata["object_id"] == 8
    assert reclaim_drafts[3].metadata["action"] == ObjectChangeAction.REMOVED
    assert reclaim_drafts[3].metadata["cause"] == ObjectChangeCause.SHALLOW_RULE
    assert reclaim_drafts[4].metadata["cause"] == TerrainChangeCause.SHALLOW_RULE
    assert reclaim_drafts[4].metadata["coord"] == {"x": 1, "y": 2}
    assert reclaim_drafts[4].metadata["before_terrain"] == "sea"
    assert reclaim_drafts[4].metadata["after_terrain"] == "shallow"
    world.events.clear()

    # 4. 植林・農場（新規＆増築）・工場（新規）・採掘場（新規）
    c_forest = OffsetCoord(0, 1)
    c_farm = OffsetCoord(1, 1)
    c_factory = OffsetCoord(2, 1)
    c_mine = OffsetCoord(3, 1)
    sector.set_terrain(c_mine, "mountain")
    for code, coord, expected_type, init_scale in (
        ("FOREST", c_forest, "woods", WOODS_INITIAL_SCALE),
        ("FARM", c_farm, "farm", FARM_INITIAL_SCALE),
        ("FACTORY", c_factory, "factory", FACTORY_INITIAL_SCALE),
        ("MINE", c_mine, "mine", MINE_INITIAL_SCALE),
    ):
        sector.reservations = [make_reservation(f"r-{code}", code, coord)]
        execute_commands_stage(world, [sector.sector_id])
        facility_drafts = world.events.drafts
        assert [d.event_type for d in facility_drafts] == [
            ClassicEventType.COMMAND_EXECUTE,
            ClassicEventType.OBJECT_CHANGE,
        ]
        cmd_ev, obj_ev = facility_drafts
        assert cmd_ev.action_id == obj_ev.action_id
        obj = sector.get_object(coord)
        assert obj is not None
        assert obj_ev.metadata["object_id"] == obj.object_id
        assert obj_ev.metadata["object_type"] == expected_type
        assert obj_ev.metadata["action"] == ObjectChangeAction.CREATED
        assert obj_ev.metadata["cause"] == ObjectChangeCause.COMMAND
        assert obj_ev.metadata["coord"] == {"x": coord.x, "y": coord.y}
        assert "before_scale" not in obj_ev.metadata
        assert obj_ev.metadata["after_scale"] == init_scale
        world.events.clear()

    # 農場の増築
    sector.reservations = [make_reservation("r-farm-up", "FARM", c_farm)]
    execute_commands_stage(world, [sector.sector_id])
    assert [d.event_type for d in world.events.drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.OBJECT_CHANGE,
    ]
    farm_up = world.events.drafts[1]
    assert farm_up.metadata["action"] == ObjectChangeAction.UPDATED
    assert farm_up.metadata["before_scale"] == FARM_INITIAL_SCALE
    assert farm_up.metadata["after_scale"] == FARM_INITIAL_SCALE + FARM_UPGRADE_STEP
    assert farm_up.metadata["delta"] == FARM_UPGRADE_STEP
    world.events.clear()

    # 5. 掘削（海で油田発見・変動コスト・同一 action_id・ctx.cost 復元）
    oil_seed = find_seed_for_roll(5 * EXCAVATION_OIL_PERMILLE_PER_UNIT, should_hit=True)
    oil_sector = make_sector(width=4, height=4, default_terrain="sea", funds=5000)
    oil_world = make_world([oil_sector], global_turn=1, seed=oil_seed)
    c_oil = OffsetCoord(0, 0)
    oil_spec = get_command_spec("EXCAVATION")
    assert oil_spec is not None
    oil_ctx = make_command_context(
        oil_world, oil_sector, "EXCAVATION", c_oil, params={"scale": 1000}
    )
    original_cost = oil_ctx.cost
    with oil_world.events.action_scope():
        execute_command(oil_spec, oil_ctx)
    assert oil_ctx.cost == original_cost
    oil_drafts = oil_world.events.drafts
    assert [d.event_type for d in oil_drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.OBJECT_CHANGE,
    ]
    assert oil_drafts[0].action_id == oil_drafts[1].action_id
    assert oil_drafts[0].metadata["cost"] == 1000
    assert oil_drafts[0].metadata["params"] == {"scale": 1000}
    discovered = oil_sector.get_object(c_oil)
    assert discovered is not None
    assert oil_drafts[1].metadata["object_id"] == discovered.object_id
    assert oil_drafts[1].metadata["object_type"] == "oil_field"
    assert oil_drafts[1].metadata["action"] == ObjectChangeAction.CREATED
    assert oil_drafts[1].metadata["cause"] == ObjectChangeCause.EXCAVATION
    assert oil_drafts[1].metadata["coord"] == {"x": 0, "y": 0}

    # 6. 食料輸出（FAST） & 誘致活動（NORMAL）
    sector.reservations = [
        make_reservation("r-export", "EXPORT_FOOD", params={"exportAmount": 20000}),
        make_reservation("r-recruit", "RECRUIT"),
    ]
    execute_commands_stage(world, [sector.sector_id])
    end_drafts = world.events.drafts
    assert [d.event_type for d in end_drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.RESOURCE_CHANGE,
        ClassicEventType.RESOURCE_CHANGE,
        ClassicEventType.COMMAND_EXECUTE,
    ]
    export_cmd, export_food_ev, export_funds_ev, recruit_draft = end_drafts
    assert export_cmd.metadata["params"] == {"exportAmount": 20000}
    assert "coord" not in export_cmd.metadata
    assert export_food_ev.metadata["resource_type"] == ResourceType.FOOD
    assert export_food_ev.metadata["delta"] == -20000
    assert export_food_ev.metadata["cause"] == ResourceChangeCause.EXPORT_FOOD
    assert export_funds_ev.metadata["resource_type"] == ResourceType.FUNDS
    assert export_funds_ev.metadata["delta"] == 20
    assert export_funds_ev.metadata["cause"] == ResourceChangeCause.EXPORT_FOOD
    assert len({export_cmd.action_id, export_food_ev.action_id, export_funds_ev.action_id}) == 1
    assert recruit_draft.metadata["command_code"] == "RECRUIT"
    assert export_cmd.action_id != recruit_draft.action_id


def test_command_skipped_events_cover_all_reasons_and_unknown_command() -> None:
    """未登録・未対応・全 CheckReason のスキップイベントが発行されることを確認する。"""
    sector = make_sector(width=4, height=4, funds=100, food=5000)
    sector.set_terrain(OffsetCoord(0, 0), "sea")
    sector.set_object(
        MapObjectState(
            object_id=9,
            layer_id=SURFACE_LAYER_ID,
            coord_x=1,
            coord_y=0,
            object_type="woods",
            scale=100,
        )
    )
    sector.set_object(
        MapObjectState(
            object_id=10,
            layer_id=SURFACE_LAYER_ID,
            coord_x=2,
            coord_y=0,
            object_type="farm",
            scale=FARM_MAX_SCALE,
        )
    )
    sector.reservations = [
        make_reservation("u1", "UNKNOWN_CMD", OffsetCoord(0, 0)),
        make_reservation("u2", "MISSILE_NORMAL", OffsetCoord(0, 0)),
        make_reservation("u3", "RECRUIT"),
        make_reservation("u4", "FARM", OffsetCoord(0, 0)),
        make_reservation("u5", "FOREST", OffsetCoord(1, 0)),
        make_reservation("u6", "FARM", OffsetCoord(2, 0)),
        make_reservation("u7", "EXPORT_FOOD", params={"exportAmount": 10000}),
        make_reservation("u8", "EXCAVATION", OffsetCoord(3, 0), params={"scale": 100}),
    ]
    world = make_world([sector])

    execute_commands_stage(world, [sector.sector_id])

    skipped = world.events.drafts
    assert all(d.event_type == ClassicEventType.COMMAND_SKIPPED for d in skipped)
    reasons = [d.metadata["reason"] for d in skipped]
    assert reasons == [
        str(CheckReason.UNSUPPORTED_COMMAND),
        str(CheckReason.UNSUPPORTED_COMMAND),
        str(CheckReason.INSUFFICIENT_FUNDS),
        str(CheckReason.INVALID_TERRAIN),
        str(CheckReason.INVALID_OBJECT),
        str(CheckReason.MAX_SCALE_REACHED),
        str(CheckReason.INSUFFICIENT_FOOD),
        str(CheckReason.INVALID_PARAMS),
    ]
    assert skipped[0].metadata["coord"] == {"x": 0, "y": 0}
    assert skipped[2].metadata["command_code"] == "RECRUIT"
    assert "coord" not in skipped[2].metadata


def test_fast_command_bundles_executions_and_interrupt_skip_in_same_action_id() -> None:
    """FAST 連続消化と途中中断時のスキップが同一 action_id で束ねられることを確認する。"""
    sector = make_sector(width=4, height=4, funds=250)
    coord = OffsetCoord(0, 0)
    sector.set_terrain(coord, "wasteland")
    sector.reservations = [
        make_reservation("fast-3", "LEVELING_FAST", coord, params={"stackCount": 3}),
    ]
    world = make_world([sector])

    execute_commands_stage(world, [sector.sector_id])

    drafts = world.events.drafts
    assert [d.event_type for d in drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.TERRAIN_CHANGE,
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.COMMAND_SKIPPED,
    ]
    assert len({d.action_id for d in drafts}) == 1
    assert drafts[3].metadata["reason"] == str(CheckReason.INSUFFICIENT_FUNDS)
    assert sector.funds == 50


@pytest.mark.parametrize(
    ("command_code", "expected_object_type", "expected_scale"),
    [
        ("FOREST", "woods", WOODS_INITIAL_SCALE),
        ("FARM", "farm", FARM_INITIAL_SCALE),
        ("FACTORY", "factory", FACTORY_INITIAL_SCALE),
    ],
)
@pytest.mark.parametrize("town_scale", [500, 5000, 15000])
def test_plain_based_facilities_replace_village_town_and_city(
    command_code: str,
    expected_object_type: str,
    expected_scale: int,
    town_scale: int,
) -> None:
    """植林・農場整備・工場建設が村・町・都市上で実行でき、施設に置き換わることを確認する。"""
    sector = make_sector(width=4, height=4, funds=5000, food=50000)
    world = make_world([sector], global_turn=1, seed=42)
    coord = OffsetCoord(x=1, y=1)
    sector.set_terrain(coord, "plains")
    sector.set_object(
        MapObjectState(
            object_id=101,
            layer_id=SURFACE_LAYER_ID,
            coord_x=coord.x,
            coord_y=coord.y,
            object_type="town",
            scale=town_scale,
        )
    )

    spec = get_command_spec(command_code)
    assert spec is not None
    ctx = make_command_context(world, sector, command_code, coord)
    assert evaluate_command(spec, ctx).ok is True

    with world.events.action_scope():
        execute_command(spec, ctx)

    replaced = sector.get_object(coord)
    assert replaced is not None
    assert replaced.object_type == expected_object_type
    assert replaced.scale == expected_scale
    assert replaced.object_id != 101

    drafts = world.events.drafts
    assert [d.event_type for d in drafts] == [
        ClassicEventType.COMMAND_EXECUTE,
        ClassicEventType.OBJECT_CHANGE,
        ClassicEventType.OBJECT_CHANGE,
    ]
    assert len({d.action_id for d in drafts}) == 1
    assert drafts[1].metadata["action"] == ObjectChangeAction.REMOVED
    assert drafts[1].metadata["cause"] == ObjectChangeCause.COMMAND
    assert drafts[1].metadata["object_id"] == 101
    assert drafts[1].metadata["object_type"] == "town"
    assert drafts[1].metadata["before_scale"] == town_scale
    assert drafts[1].metadata["command_code"] == command_code
    assert drafts[2].metadata["action"] == ObjectChangeAction.CREATED
    assert drafts[2].metadata["cause"] == ObjectChangeCause.COMMAND
    assert drafts[2].metadata["object_id"] == replaced.object_id
    assert drafts[2].metadata["object_type"] == expected_object_type
    assert drafts[2].metadata["after_scale"] == expected_scale
    assert drafts[2].metadata["command_code"] == command_code


_ALL_TERRAIN_OBJECT_CASES: dict[str, tuple[str, bool, str | None, int | None]] = {
    "sea": ("sea", False, None, None),
    "shallow": ("shallow", False, None, None),
    "oil_field": ("sea", False, "oil_field", None),
    "wasteland": ("wasteland", False, None, None),
    "wasteland_impact": ("wasteland", True, None, None),
    "plains": ("plains", False, None, None),
    "village": ("plains", False, "town", 500),
    "town": ("plains", False, "town", 5000),
    "city": ("plains", False, "town", 15000),
    "woods": ("plains", False, "woods", 500),
    "farm": ("plains", False, "farm", 10000),
    "factory": ("plains", False, "factory", 30000),
    "mountain": ("mountain", False, None, None),
    "mine": ("mountain", False, "mine", 5000),
}

_ALLOWED_CASES_BY_COMMAND: dict[str, frozenset[str]] = {
    "LEVELING": frozenset(
        {
            "wasteland",
            "wasteland_impact",
            "plains",
            "village",
            "town",
            "city",
            "woods",
            "farm",
            "factory",
        }
    ),
    "LEVELING_FAST": frozenset(
        {
            "wasteland",
            "wasteland_impact",
            "plains",
            "village",
            "town",
            "city",
            "woods",
            "farm",
            "factory",
        }
    ),
    "RECLAIM": frozenset({"sea", "shallow", "oil_field"}),
    "EXCAVATION": frozenset(
        {
            "wasteland",
            "wasteland_impact",
            "plains",
            "village",
            "town",
            "city",
            "woods",
            "farm",
            "factory",
            "mountain",
            "mine",
            "shallow",
            "sea",
        }
    ),
    "FOREST": frozenset({"plains", "village", "town", "city"}),
    "FARM": frozenset({"plains", "village", "town", "city", "farm"}),
    "FACTORY": frozenset({"plains", "village", "town", "city", "factory"}),
    "MINE": frozenset({"mountain", "mine"}),
}


@pytest.mark.parametrize("command_code", list(_ALLOWED_CASES_BY_COMMAND.keys()))
@pytest.mark.parametrize("case_name", list(_ALL_TERRAIN_OBJECT_CASES.keys()))
def test_command_allowed_terrains_and_objects_match_spec(
    command_code: str,
    case_name: str,
) -> None:
    """座標指定コマンドの実行可能地形・オブジェクト判定が仕様書と一致することを確認する。"""
    terrain, has_impact, object_type, scale = _ALL_TERRAIN_OBJECT_CASES[case_name]
    sector = make_sector(width=4, height=4, funds=5000, food=50000)
    world = make_world([sector], global_turn=1, seed=42)
    coord = OffsetCoord(x=0, y=0)
    sector.set_terrain(coord, terrain, has_impact_mark=has_impact)
    if object_type is not None:
        sector.set_object(
            MapObjectState(
                object_id=1,
                layer_id=SURFACE_LAYER_ID,
                coord_x=coord.x,
                coord_y=coord.y,
                object_type=object_type,
                scale=scale,
            )
        )

    spec = get_command_spec(command_code)
    assert spec is not None
    result = evaluate_command(spec, make_command_context(world, sector, command_code, coord))
    expected_ok = case_name in _ALLOWED_CASES_BY_COMMAND[command_code]
    assert result.ok is expected_ok, f"{command_code} on {case_name}: got {result}"


@pytest.mark.parametrize("command_code", ["LEVELING", "LEVELING_FAST"])
def test_leveling_rejects_mine_object_even_on_plains(command_code: str) -> None:
    """整地・地ならしは山系オブジェクト（採掘場）を対象外として拒否することを確認する。"""
    sector = make_sector(width=4, height=4, funds=5000, food=50000)
    world = make_world([sector], global_turn=1, seed=42)
    coord = OffsetCoord(x=0, y=0)
    sector.set_terrain(coord, "plains")
    sector.set_object(
        MapObjectState(
            object_id=1,
            layer_id=SURFACE_LAYER_ID,
            coord_x=coord.x,
            coord_y=coord.y,
            object_type="mine",
            scale=5000,
        )
    )

    spec = get_command_spec(command_code)
    assert spec is not None
    result = evaluate_command(spec, make_command_context(world, sector, command_code, coord))
    assert result.ok is False
    assert result.reason == CheckReason.INVALID_OBJECT
