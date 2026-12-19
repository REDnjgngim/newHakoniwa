"""クラシック箱庭イベントの日本語テキストおよび構造化 metadata 生成ヘルパー。"""

from collections.abc import Mapping

from app.core.events import EventCollector, EventDraft, EventVisibility
from app.core.hex import OffsetCoord
from app.realms.classic.logs.events import (
    ClassicEventType,
    PopulationChangeCause,
    ResourceChangeCause,
    ResourceType,
    TerrainChangeCause,
)
from app.realms.classic.masters.definitions import (
    COMMAND_MASTERS,
    TERRAIN_MASTERS,
    ObjectType,
)

_TERRAIN_NAMES: dict[str, str] = {
    str(item["terrain_type"]): item["name"] for item in TERRAIN_MASTERS
}
_COMMAND_NAMES: dict[str, str] = {item["command_code"]: item["name"] for item in COMMAND_MASTERS}
_OBJECT_NAMES: dict[str, str] = {
    ObjectType.TOWN: "町",
    ObjectType.WOODS: "森",
    ObjectType.FARM: "農場",
    ObjectType.FACTORY: "工場",
    ObjectType.MINE: "採掘場",
    ObjectType.OIL_FIELD: "海底油田",
}
_SKIP_REASON_LABELS: dict[str, str] = {
    "unsupported_command": "未対応のコマンド",
    "insufficient_funds": "資金不足",
    "invalid_terrain": "対象外の地形",
    "invalid_object": "対象外の施設",
    "max_scale_reached": "規模上限到達",
    "insufficient_food": "食料不足",
    "invalid_params": "不正なパラメータ",
}


def resolve_sector_name(name: str | None) -> str:
    """表示用の島名を解決する。空文字・空白のみ・``None`` は ``"島"`` を返す。"""
    stripped = name.strip() if name is not None else ""
    return stripped or "島"


def get_terrain_label(terrain_type: str) -> str:
    """地形種別コードに対応する日本語表示名を返す。"""
    return _TERRAIN_NAMES.get(terrain_type, terrain_type)


def get_object_label(object_type: str) -> str:
    """オブジェクト種別コードに対応する日本語表示名を返す。"""
    return _OBJECT_NAMES.get(object_type, object_type)


def get_command_label(command_code: str, fallback_name: str | None = None) -> str:
    """コマンドコードに対応する日本語表示名を返す。"""
    if fallback_name is not None and fallback_name.strip():
        return fallback_name.strip()
    return _COMMAND_NAMES.get(command_code, command_code)


def get_skip_reason_label(reason: str) -> str:
    """コマンドスキップ理由コードに対応する日本語表示名を返す。"""
    return _SKIP_REASON_LABELS.get(reason, reason)


def _coord_to_metadata(coord: OffsetCoord) -> dict[str, int]:
    return {"x": coord.x, "y": coord.y}


def _format_coord(coord: OffsetCoord | None) -> str:
    if coord is None:
        return ""
    return f"({coord.x}, {coord.y})"


def _add_if_present(metadata: dict[str, object], key: str, value: object) -> None:
    if value is not None:
        metadata[key] = value


def emit_command_executed(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    command_code: str,
    command_name: str | None,
    command_type: str,
    cost: int,
    coord: OffsetCoord | None = None,
    params: Mapping[str, object] | None = None,
    object_id: str | None = None,
    object_type: str | None = None,
    removed_object_id: str | None = None,
    removed_object_type: str | None = None,
    before_terrain: str | None = None,
    after_terrain: str | None = None,
    before_scale: int | None = None,
    after_scale: int | None = None,
    extra_metadata: Mapping[str, object] | None = None,
) -> EventDraft:
    """コマンド成功イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    label = get_command_label(command_code, command_name)
    text = f"{island}{_format_coord(coord)}で{label}が行われました。"

    metadata: dict[str, object] = {
        "command_code": command_code,
        "command_type": command_type,
        "cost": cost,
    }
    if coord is not None:
        metadata["coord"] = _coord_to_metadata(coord)
    if params is not None:
        metadata["params"] = dict(params)
    _add_if_present(metadata, "object_id", object_id)
    _add_if_present(metadata, "object_type", object_type)
    _add_if_present(metadata, "removed_object_id", removed_object_id)
    _add_if_present(metadata, "removed_object_type", removed_object_type)
    _add_if_present(metadata, "before_terrain", before_terrain)
    _add_if_present(metadata, "after_terrain", after_terrain)
    _add_if_present(metadata, "before_scale", before_scale)
    _add_if_present(metadata, "after_scale", after_scale)
    if extra_metadata is not None:
        for key, value in extra_metadata.items():
            _add_if_present(metadata, key, value)

    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.COMMAND_EXECUTED,
        text=text,
        metadata=metadata,
    )


def emit_command_skipped(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    command_code: str,
    reason: str,
    command_name: str | None = None,
    command_type: str | None = None,
    coord: OffsetCoord | None = None,
) -> EventDraft:
    """コマンドスキップイベントを発行する。"""
    island = resolve_sector_name(sector_name)
    label = get_command_label(command_code, command_name)
    reason_label = get_skip_reason_label(reason)
    text = f"{island}{_format_coord(coord)}の{label}は{reason_label}のため実行できませんでした。"

    metadata: dict[str, object] = {
        "command_code": command_code,
        "reason": reason,
    }
    _add_if_present(metadata, "command_type", command_type)
    if coord is not None:
        metadata["coord"] = _coord_to_metadata(coord)

    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.COMMAND_SKIPPED,
        text=text,
        metadata=metadata,
    )


def emit_buried_treasure(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    command_code: str,
    amount: int,
    coord: OffsetCoord | None = None,
) -> EventDraft:
    """埋蔵金発見イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    command_label = get_command_label(command_code)
    text = f"{island}での{command_label}中に、{amount:,}億円もの埋蔵金が発見されました。"

    metadata: dict[str, object] = {
        "command_code": command_code,
        "amount": amount,
    }
    if coord is not None:
        metadata["coord"] = _coord_to_metadata(coord)

    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.BURIED_TREASURE,
        text=text,
        metadata=metadata,
    )


def emit_terrain_change(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    before_terrain: str,
    after_terrain: str,
    cause: str,
    removed_object_id: str | None = None,
    removed_object_type: str | None = None,
) -> EventDraft:
    """副次的な地形変化イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    before_label = get_terrain_label(before_terrain)
    after_label = get_terrain_label(after_terrain)
    if cause == TerrainChangeCause.SHALLOW_RULE:
        text = (
            f"{island}{_format_coord(coord)}の{before_label}は"
            f"浅瀬の法則により{after_label}になりました。"
        )
    else:
        text = f"{island}{_format_coord(coord)}の{before_label}が{after_label}に変化しました。"

    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "before_terrain": before_terrain,
        "after_terrain": after_terrain,
        "cause": cause,
    }
    _add_if_present(metadata, "removed_object_id", removed_object_id)
    _add_if_present(metadata, "removed_object_type", removed_object_type)

    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.TERRAIN_CHANGE,
        text=text,
        metadata=metadata,
    )


def emit_oil_field_discovered(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    object_id: str,
    object_type: str = ObjectType.OIL_FIELD,
) -> EventDraft:
    """海底油田発見イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    text = f"{island}{_format_coord(coord)}の掘削により海底油田が発見されました。"
    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "object_id": object_id,
        "object_type": object_type,
    }
    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.OIL_FIELD_DISCOVERED,
        text=text,
        metadata=metadata,
    )


def emit_oil_field_depleted(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    object_id: str,
    object_type: str = ObjectType.OIL_FIELD,
) -> EventDraft:
    """海底油田枯渇イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    text = f"{island}{_format_coord(coord)}の海底油田が枯渇しました。"
    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "object_id": object_id,
        "object_type": object_type,
    }
    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.OIL_FIELD_DEPLETED,
        text=text,
        metadata=metadata,
    )


def emit_town_spawned(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    object_id: str,
    scale: int,
    object_type: str = ObjectType.TOWN,
) -> EventDraft:
    """自然村発生イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    text = f"{island}{_format_coord(coord)}の平地が住民によって開拓されました。"
    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "object_id": object_id,
        "object_type": object_type,
        "scale": scale,
    }
    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.TOWN_SPAWNED,
        text=text,
        metadata=metadata,
    )


def emit_town_vanished(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    object_id: str,
    before_scale: int,
    cause: str,
    object_type: str = ObjectType.TOWN,
) -> EventDraft:
    """村・町・都市消滅イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    object_label = get_object_label(object_type)
    if cause == PopulationChangeCause.FOOD_SHORTAGE:
        text = f"{island}{_format_coord(coord)}の{object_label}は食料不足により消滅しました。"
    else:
        text = f"{island}{_format_coord(coord)}の{object_label}は消滅しました。"

    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "object_id": object_id,
        "object_type": object_type,
        "before_scale": before_scale,
        "cause": cause,
    }
    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.TOWN_VANISHED,
        text=text,
        metadata=metadata,
    )


def emit_population_change(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    object_id: str,
    before_scale: int,
    after_scale: int,
    cause: str,
    object_type: str = ObjectType.TOWN,
) -> EventDraft:
    """村・町・都市の人口増減イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    object_label = get_object_label(object_type)
    delta = after_scale - before_scale
    abs_delta = abs(delta)
    coord_text = _format_coord(coord)

    if delta > 0 and cause == PopulationChangeCause.ATTRACTED_GROWTH:
        text = (
            f"{island}{coord_text}の{object_label}が誘致により"
            f"{abs_delta:,}人増加しました（{after_scale:,}人）。"
        )
    elif delta > 0:
        text = (
            f"{island}{coord_text}の{object_label}で人口が"
            f"{abs_delta:,}人増加しました（{after_scale:,}人）。"
        )
    elif delta < 0 and cause == PopulationChangeCause.FOOD_SHORTAGE:
        text = (
            f"{island}{coord_text}の{object_label}で食料不足により人口が"
            f"{abs_delta:,}人減少しました（{after_scale:,}人）。"
        )
    elif delta < 0:
        text = (
            f"{island}{coord_text}の{object_label}で人口が"
            f"{abs_delta:,}人減少しました（{after_scale:,}人）。"
        )
    else:
        text = (
            f"{island}{coord_text}の{object_label}の人口に変化はありませんでした"
            f"（{after_scale:,}人）。"
        )

    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "object_id": object_id,
        "object_type": object_type,
        "before_scale": before_scale,
        "after_scale": after_scale,
        "delta": delta,
        "cause": cause,
    }
    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.POPULATION_CHANGE,
        text=text,
        metadata=metadata,
    )


def emit_woods_growth(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    coord: OffsetCoord,
    object_id: str,
    before_scale: int,
    after_scale: int,
    object_type: str = ObjectType.WOODS,
) -> EventDraft:
    """森の成長イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    object_label = get_object_label(object_type)
    delta = after_scale - before_scale
    text = (
        f"{island}{_format_coord(coord)}の{object_label}が成長しました"
        f"（{before_scale:,}本 → {after_scale:,}本）。"
    )

    metadata: dict[str, object] = {
        "coord": _coord_to_metadata(coord),
        "object_id": object_id,
        "object_type": object_type,
        "before_scale": before_scale,
        "after_scale": after_scale,
        "delta": delta,
    }
    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.WOODS_GROWTH,
        text=text,
        metadata=metadata,
    )


def emit_resource_change(
    collector: EventCollector,
    *,
    sector_id: int,
    sector_name: str | None,
    resource_type: str,
    delta: int,
    after_value: int,
    cause: str,
    visibility: EventVisibility = EventVisibility.PUBLIC,
    coord: OffsetCoord | None = None,
    object_id: str | None = None,
    object_type: str | None = None,
    extra_metadata: Mapping[str, object] | None = None,
) -> EventDraft:
    """資金・食料の変動イベントを発行する。"""
    island = resolve_sector_name(sector_name)
    abs_delta = abs(delta)

    if cause == ResourceChangeCause.FOOD_PRODUCTION:
        text = f"{island}で{abs_delta:,}トンの食料が生産されました。"
    elif cause == ResourceChangeCause.FOOD_CONSUMPTION:
        text = f"{island}で{abs_delta:,}トンもの食料が消費されました。"
    elif cause == ResourceChangeCause.FUNDS_INCOME:
        text = f"{island}で{abs_delta:,}億円の資金収入がありました。"
    elif cause == ResourceChangeCause.OIL_FIELD_INCOME:
        text = f"{island}{_format_coord(coord)}の海底油田から{abs_delta:,}億円の収益がありました。"
    elif cause == ResourceChangeCause.EXCESS_FOOD_CONVERSION:
        if resource_type == ResourceType.FUNDS:
            text = f"{island}で食料の超過分が換金され、{abs_delta:,}億円を得ました。"
        else:
            text = f"{island}で上限を超えた食料{abs_delta:,}トンが換金されました。"
    elif cause == ResourceChangeCause.FUNDS_CAP:
        text = f"{island}で資金が上限を超えたため、{abs_delta:,}億円が切り捨てられました。"
    else:
        if resource_type == ResourceType.FUNDS:
            label, unit = "資金", "億円"
        elif resource_type == ResourceType.FOOD:
            label, unit = "食料", "トン"
        else:
            label, unit = resource_type, ""
        text = f"{island}の{label}が{delta:+,}{unit}変動しました（現在{after_value:,}{unit}）。"

    metadata: dict[str, object] = {
        "resource_type": resource_type,
        "delta": delta,
        "after_value": after_value,
        "cause": cause,
    }
    if coord is not None:
        metadata["coord"] = _coord_to_metadata(coord)
    _add_if_present(metadata, "object_id", object_id)
    _add_if_present(metadata, "object_type", object_type)
    if extra_metadata is not None:
        for key, value in extra_metadata.items():
            _add_if_present(metadata, key, value)

    return collector.emit(
        sector_id=sector_id,
        event_type=ClassicEventType.RESOURCE_CHANGE,
        text=text,
        metadata=metadata,
        visibility=visibility,
    )
