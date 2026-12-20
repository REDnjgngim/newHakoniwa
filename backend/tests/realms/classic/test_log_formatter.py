"""クラシック箱庭イベント定義・フォーマッタの単体テスト。"""

import ast
import json
from pathlib import Path

from app.core.events import EventCollector, EventVisibility
from app.core.hex import OffsetCoord
from app.realms.classic.logs.events import (
    ClassicEventType,
    ObjectChangeAction,
    ObjectChangeCause,
    ResourceChangeCause,
    ResourceType,
    TerrainChangeCause,
)
from app.realms.classic.logs.formatter import (
    emit_command_execute,
    emit_command_skipped,
    emit_object_change,
    emit_resource_change,
    emit_terrain_change,
    get_command_label,
    get_object_label,
    get_skip_reason_label,
    get_terrain_label,
    resolve_sector_name,
)


def _new_collector() -> EventCollector:
    return EventCollector(action_id_factory=lambda: 1)


def test_resolve_sector_name_and_label_helpers() -> None:
    """島名フォールバックおよび各種日本語ラベル変換を確認する。"""
    assert resolve_sector_name("七夕島") == "七夕島"
    assert resolve_sector_name("  七夕島  ") == "七夕島"
    assert resolve_sector_name("") == "島"
    assert resolve_sector_name("   ") == "島"
    assert resolve_sector_name(None) == "島"

    assert get_terrain_label("sea") == "海"
    assert get_terrain_label("shallow") == "浅瀬"
    assert get_terrain_label("unknown_terrain") == "unknown_terrain"
    assert get_object_label("oil_field") == "海底油田"
    assert get_object_label("unknown_object") == "unknown_object"
    assert get_command_label("LEVELING") == "整地"
    assert get_command_label("LEVELING", "カスタム整地") == "カスタム整地"
    assert get_command_label("UNKNOWN_CMD") == "UNKNOWN_CMD"

    expected_skip_reasons = {
        "unsupported_command": "未対応のコマンド",
        "insufficient_funds": "資金不足",
        "invalid_terrain": "対象外の地形",
        "invalid_object": "対象外の施設",
        "max_scale_reached": "規模上限到達",
        "insufficient_food": "食料不足",
        "invalid_params": "不正なパラメータ",
    }
    for code, label in expected_skip_reasons.items():
        assert get_skip_reason_label(code) == label
    assert get_skip_reason_label("other") == "other"


def test_event_type_enum_is_organized_into_five_categories() -> None:
    """ClassicEventType が 5 カテゴリに整理されていることを確認する。"""
    assert [member.value for member in ClassicEventType] == [
        "command_execute",
        "command_skipped",
        "terrain_change",
        "object_change",
        "resource_change",
    ]


def test_emit_command_execute_and_skipped() -> None:
    """command_execute と command_skipped のテキストおよび metadata を確認する。"""
    collector = _new_collector()
    coord = OffsetCoord(x=8, y=7)

    executed = emit_command_execute(
        collector,
        sector_id=1,
        sector_name="七夕島",
        command_code="LEVELING",
        command_name="整地",
        command_type="normal",
        cost=5,
        coord=coord,
        params={"amount": 1},
        extra_metadata={"note": "ok", "ignored": None},
    )
    assert executed.event_type == ClassicEventType.COMMAND_EXECUTE
    assert executed.text == "七夕島(8, 7)で整地を実行しました。"
    assert executed.metadata == {
        "command_code": "LEVELING",
        "command_type": "normal",
        "cost": 5,
        "coord": {"x": 8, "y": 7},
        "params": {"amount": 1},
        "note": "ok",
    }
    assert executed.visibility == EventVisibility.PUBLIC

    minimal = emit_command_execute(
        collector,
        sector_id=1,
        sector_name="",
        command_code="RECRUIT",
        command_name=None,
        command_type="normal",
        cost=1000,
    )
    assert minimal.text == "島で誘致活動を実行しました。"
    assert set(minimal.metadata.keys()) == {"command_code", "command_type", "cost"}

    skipped_with_coord = emit_command_skipped(
        collector,
        sector_id=1,
        sector_name="七夕島",
        command_code="FARM",
        command_name="農場整備",
        command_type="normal",
        reason="insufficient_funds",
        coord=OffsetCoord(x=2, y=3),
    )
    assert skipped_with_coord.event_type == ClassicEventType.COMMAND_SKIPPED
    assert skipped_with_coord.text == "七夕島(2, 3)の農場整備は資金不足のため実行できませんでした。"
    assert skipped_with_coord.metadata == {
        "command_code": "FARM",
        "command_type": "normal",
        "reason": "insufficient_funds",
        "coord": {"x": 2, "y": 3},
    }

    skipped_no_coord = emit_command_skipped(
        collector,
        sector_id=1,
        sector_name=None,
        command_code="EXPORT_FOOD",
        reason="insufficient_food",
    )
    assert skipped_no_coord.text == "島の食料輸出は食料不足のため実行できませんでした。"
    assert set(skipped_no_coord.metadata.keys()) == {"command_code", "reason"}

    json.dumps([d.metadata for d in collector.drafts])


def test_emit_terrain_change() -> None:
    """terrain_change の各要因テキストと metadata を確認する。"""
    collector = _new_collector()
    coord = OffsetCoord(x=4, y=5)

    cmd_terrain = emit_terrain_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        before_terrain="wasteland",
        after_terrain="plains",
        cause=TerrainChangeCause.COMMAND,
        command_code="LEVELING",
    )
    assert cmd_terrain.event_type == ClassicEventType.TERRAIN_CHANGE
    assert cmd_terrain.text == "七夕島(4, 5)が平地になりました。"
    assert cmd_terrain.metadata == {
        "coord": {"x": 4, "y": 5},
        "before_terrain": "wasteland",
        "after_terrain": "plains",
        "cause": "command",
        "command_code": "LEVELING",
    }

    shallow = emit_terrain_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        before_terrain="sea",
        after_terrain="shallow",
        cause=TerrainChangeCause.SHALLOW_RULE,
        command_code="RECLAIM",
    )
    assert shallow.text == "七夕島(4, 5)の海は浅瀬の法則により浅瀬になりました。"
    assert shallow.metadata["cause"] == "shallow_rule"

    other = emit_terrain_change(
        collector,
        sector_id=1,
        sector_name="",
        coord=coord,
        before_terrain="shallow",
        after_terrain="plains",
        cause="other_cause",
    )
    assert other.text == "島(4, 5)の浅瀬が平地に変化しました。"
    assert "command_code" not in other.metadata

    json.dumps([d.metadata for d in collector.drafts])


def test_emit_object_change_variants() -> None:
    """object_change の生成・更新・撤去テキストおよび metadata を確認する。"""
    collector = _new_collector()
    coord = OffsetCoord(x=11, y=7)

    spawned = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=1,
        object_type="town",
        action=ObjectChangeAction.CREATED,
        cause=ObjectChangeCause.NATURAL_SPAWN,
        after_scale=100,
    )
    assert spawned.event_type == ClassicEventType.OBJECT_CHANGE
    assert spawned.text == "七夕島(11, 7)の平地が住民によって開拓されました。"
    assert spawned.metadata == {
        "coord": {"x": 11, "y": 7},
        "object_id": 1,
        "object_type": "town",
        "action": "created",
        "cause": "natural_spawn",
        "after_scale": 100,
        "delta": 100,
    }

    oil_found = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=OffsetCoord(x=4, y=5),
        object_id=2,
        object_type="oil_field",
        action=ObjectChangeAction.CREATED,
        cause=ObjectChangeCause.EXCAVATION,
        command_code="EXCAVATION",
    )
    assert oil_found.text == "七夕島(4, 5)の掘削により海底油田が発見されました。"
    assert "delta" not in oil_found.metadata

    farm_built = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=OffsetCoord(x=2, y=2),
        object_id=3,
        object_type="farm",
        action=ObjectChangeAction.CREATED,
        cause=ObjectChangeCause.COMMAND,
        after_scale=10000,
        command_code="FARM",
    )
    assert farm_built.text == "七夕島(2, 2)に農場が建設されました（規模 10,000）。"

    oil_depleted = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=OffsetCoord(x=4, y=5),
        object_id=2,
        object_type="oil_field",
        action=ObjectChangeAction.REMOVED,
        cause=ObjectChangeCause.DEPLETION,
    )
    assert oil_depleted.text == "七夕島(4, 5)の海底油田が枯渇しました。"

    town_vanished = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=1,
        object_type="town",
        action=ObjectChangeAction.REMOVED,
        cause=ObjectChangeCause.FOOD_SHORTAGE,
        before_scale=100,
        after_scale=0,
    )
    assert town_vanished.text == "七夕島(11, 7)の町は食料不足により消滅しました。"
    assert town_vanished.metadata["delta"] == -100

    cmd_removed = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=4,
        object_type="woods",
        action=ObjectChangeAction.REMOVED,
        cause=ObjectChangeCause.COMMAND,
        before_scale=500,
        command_code="LEVELING",
    )
    assert cmd_removed.text == "七夕島(11, 7)の森が整地により撤去されました。"

    shallow_removed = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=5,
        object_type="oil_field",
        action=ObjectChangeAction.REMOVED,
        cause=ObjectChangeCause.SHALLOW_RULE,
    )
    assert shallow_removed.text == "七夕島(11, 7)の海底油田は浅瀬の法則により撤去されました。"

    pop_natural = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=1,
        object_type="town",
        action=ObjectChangeAction.UPDATED,
        cause=ObjectChangeCause.NATURAL_GROWTH,
        before_scale=100,
        after_scale=1200,
    )
    assert pop_natural.text == "七夕島(11, 7)の町で人口が1,100人増加しました（1,200人）。"
    assert pop_natural.metadata["delta"] == 1100

    pop_attracted = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=1,
        object_type="town",
        action=ObjectChangeAction.UPDATED,
        cause=ObjectChangeCause.ATTRACTED_GROWTH,
        before_scale=1200,
        after_scale=1500,
    )
    assert pop_attracted.text == "七夕島(11, 7)の町が誘致により300人増加しました（1,500人）。"

    pop_shortage = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=coord,
        object_id=1,
        object_type="town",
        action=ObjectChangeAction.UPDATED,
        cause=ObjectChangeCause.FOOD_SHORTAGE,
        before_scale=1500,
        after_scale=1200,
    )
    assert (
        pop_shortage.text == "七夕島(11, 7)の町で食料不足により人口が300人減少しました（1,200人）。"
    )
    assert pop_shortage.metadata["delta"] == -300

    woods = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=OffsetCoord(x=1, y=2),
        object_id=6,
        object_type="woods",
        action=ObjectChangeAction.UPDATED,
        cause=ObjectChangeCause.NATURAL_GROWTH,
        before_scale=100,
        after_scale=200,
    )
    assert woods.text == "七夕島(1, 2)の森が成長しました（100本 → 200本）。"
    assert woods.metadata["delta"] == 100

    farm_up = emit_object_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        coord=OffsetCoord(x=2, y=2),
        object_id=3,
        object_type="farm",
        action=ObjectChangeAction.UPDATED,
        cause=ObjectChangeCause.COMMAND,
        before_scale=10000,
        after_scale=12000,
        command_code="FARM",
    )
    assert farm_up.text == "七夕島(2, 2)の農場の規模が変化しました（10,000 → 12,000）。"
    assert farm_up.metadata["delta"] == 2000

    json.dumps([d.metadata for d in collector.drafts])


def test_emit_resource_change_all_causes_and_visibility() -> None:
    """資源変動イベントの各要因・可視性・オブジェクト付与を確認する。"""
    collector = _new_collector()

    treasure = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FUNDS,
        delta=411,
        after_value=1411,
        cause=ResourceChangeCause.BURIED_TREASURE,
        coord=OffsetCoord(x=8, y=7),
        extra_metadata={"command_code": "LEVELING"},
    )
    assert treasure.event_type == ClassicEventType.RESOURCE_CHANGE
    assert treasure.text == "七夕島での整地中に、411億円もの埋蔵金が発見されました。"
    assert treasure.visibility == EventVisibility.PUBLIC
    assert treasure.metadata == {
        "resource_type": "funds",
        "delta": 411,
        "after_value": 1411,
        "cause": "buried_treasure",
        "coord": {"x": 8, "y": 7},
        "command_code": "LEVELING",
    }

    export_food = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FOOD,
        delta=-20000,
        after_value=10000,
        cause=ResourceChangeCause.EXPORT_FOOD,
        extra_metadata={"command_code": "EXPORT_FOOD"},
    )
    assert export_food.text == "七夕島で20,000トンの食料を輸出しました。"

    export_funds = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FUNDS,
        delta=20,
        after_value=1020,
        cause=ResourceChangeCause.EXPORT_FOOD,
        extra_metadata={"command_code": "EXPORT_FOOD"},
    )
    assert export_funds.text == "七夕島で食料輸出により20億円を得ました。"

    food_prod = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FOOD,
        delta=7200,
        after_value=7200,
        cause=ResourceChangeCause.FOOD_PRODUCTION,
        visibility=EventVisibility.SECRET,
    )
    assert food_prod.text == "七夕島で7,200トンの食料が生産されました。"
    assert food_prod.visibility == EventVisibility.SECRET

    food_cons = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FOOD,
        delta=-1400,
        after_value=5800,
        cause=ResourceChangeCause.FOOD_CONSUMPTION,
        visibility=EventVisibility.SECRET,
    )
    assert food_cons.text == "七夕島で1,400トンもの食料が消費されました。"
    assert food_cons.visibility == EventVisibility.SECRET

    funds_inc = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FUNDS,
        delta=500,
        after_value=1500,
        cause=ResourceChangeCause.FUNDS_INCOME,
        visibility=EventVisibility.SECRET,
    )
    assert funds_inc.text == "七夕島で500億円の資金収入がありました。"
    assert funds_inc.visibility == EventVisibility.SECRET

    oil_inc = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FUNDS,
        delta=1000,
        after_value=2500,
        cause=ResourceChangeCause.OIL_FIELD_INCOME,
        coord=OffsetCoord(x=3, y=4),
        object_id=9,
        object_type="oil_field",
    )
    assert oil_inc.text == "七夕島(3, 4)の海底油田から1,000億円の収益がありました。"
    assert oil_inc.visibility == EventVisibility.PUBLIC
    assert oil_inc.metadata == {
        "resource_type": "funds",
        "delta": 1000,
        "after_value": 2500,
        "cause": "oil_field_income",
        "coord": {"x": 3, "y": 4},
        "object_id": 9,
        "object_type": "oil_field",
    }

    excess_funds = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="七夕島",
        resource_type=ResourceType.FUNDS,
        delta=58,
        after_value=2558,
        cause=ResourceChangeCause.EXCESS_FOOD_CONVERSION,
        extra_metadata={"excess_food": 580, "ignored": None},
    )
    assert excess_funds.text == "七夕島で食料の超過分が換金され、58億円を得ました。"
    assert excess_funds.metadata["excess_food"] == 580
    assert "ignored" not in excess_funds.metadata

    funds_cap = emit_resource_change(
        collector,
        sector_id=1,
        sector_name="",
        resource_type=ResourceType.FUNDS,
        delta=-200,
        after_value=999999,
        cause=ResourceChangeCause.FUNDS_CAP,
    )
    assert funds_cap.text == "島で資金が上限を超えたため、200億円が切り捨てられました。"

    json.dumps([d.metadata for d in collector.drafts])


def test_events_and_formatter_do_not_import_engine() -> None:
    """logs/events.py と logs/formatter.py が engine モジュールを import しないことを確認する。"""
    logs_dir = Path(__file__).resolve().parents[3] / "app" / "realms" / "classic" / "logs"
    for filename in ("events.py", "formatter.py"):
        target = logs_dir / filename
        tree = ast.parse(target.read_text(encoding="utf-8"), filename=str(target))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "realms.classic.engine" not in alias.name
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                assert "realms.classic.engine" not in node.module
