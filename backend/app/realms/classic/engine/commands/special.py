from app.realms.classic.config import (
    EXCAVATION_MIN_SCALE,
    EXCAVATION_OIL_PERMILLE_PER_UNIT,
    EXCAVATION_UNIT_COST,
    EXPORT_FOOD_FUNDS_PER_UNIT,
    EXPORT_FOOD_MAX_AMOUNT,
    EXPORT_FOOD_MIN_AMOUNT,
    EXPORT_FOOD_UNIT_AMOUNT,
    PROBABILITY_DENOMINATOR,
)
from app.realms.classic.engine.commands.spec import (
    CheckReason,
    CheckResult,
    CommandExecContext,
    emit_command_execute_event,
)
from app.realms.classic.engine.state import MapObjectState
from app.realms.classic.logs.events import (
    ObjectChangeAction,
    ObjectChangeCause,
    ResourceChangeCause,
    ResourceType,
    TerrainChangeCause,
)
from app.realms.classic.logs.formatter import (
    emit_object_change,
    emit_resource_change,
    emit_terrain_change,
)
from app.realms.classic.masters.definitions import ObjectType, TerrainType
from app.realms.classic.types import CommandParamsMapping, is_strict_int


def resolve_excavation_scale(
    params: CommandParamsMapping | None,
) -> tuple[int, int] | None:
    """掘削の数量と消費額 (quantity, cost) を解決する。不正時は None。"""
    if params is None or "scale" not in params:
        return (1, EXCAVATION_UNIT_COST)

    raw_scale = params["scale"]
    if not is_strict_int(raw_scale):
        return None
    if raw_scale < EXCAVATION_MIN_SCALE or raw_scale % EXCAVATION_UNIT_COST != 0:
        return None
    return (raw_scale // EXCAVATION_UNIT_COST, raw_scale)


def check_excavation_params(ctx: CommandExecContext) -> CheckResult:
    """掘削パラメータ（scale）の妥当性を検証する。"""
    if resolve_excavation_scale(ctx.reservation.params) is None:
        return CheckResult(ok=False, reason=CheckReason.INVALID_PARAMS)
    return CheckResult(ok=True)


def resolve_excavation_cost(ctx: CommandExecContext) -> int:
    """掘削の消費資金を解決する。"""
    resolved = resolve_excavation_scale(ctx.reservation.params)
    if resolved is None:
        return EXCAVATION_UNIT_COST
    return resolved[1]


def execute_excavation(ctx: CommandExecContext) -> None:
    """掘削の 4 地形分岐および海底油田出現抽選を実行する。"""
    if ctx.coord is None:
        return
    resolved = resolve_excavation_scale(ctx.reservation.params)
    quantity = resolved[0] if resolved is not None else 1

    before_terrain = ctx.sector.get_terrain(ctx.coord).type
    after_terrain = before_terrain
    removed: MapObjectState | None = None
    discovered_oil: MapObjectState | None = None

    if before_terrain == TerrainType.MOUNTAIN:
        removed = ctx.sector.remove_object(ctx.coord)
        after_terrain = TerrainType.WASTELAND
        ctx.sector.set_terrain(ctx.coord, after_terrain)
    elif before_terrain in (TerrainType.WASTELAND, TerrainType.PLAINS):
        removed = ctx.sector.remove_object(ctx.coord)
        after_terrain = TerrainType.SHALLOW
        ctx.sector.set_terrain(ctx.coord, after_terrain)
    elif before_terrain == TerrainType.SHALLOW:
        removed = ctx.sector.remove_object(ctx.coord)
        after_terrain = TerrainType.SEA
        ctx.sector.set_terrain(ctx.coord, after_terrain)
    elif before_terrain == TerrainType.SEA:
        existing = ctx.sector.get_object(ctx.coord)
        oil_chance_permille = min(
            PROBABILITY_DENOMINATOR,
            quantity * EXCAVATION_OIL_PERMILLE_PER_UNIT,
        )
        if (
            existing is None
            and ctx.world.rng.randint(1, PROBABILITY_DENOMINATOR) <= oil_chance_permille
        ):
            discovered_oil = MapObjectState.create_surface(
                ctx.coord,
                ObjectType.OIL_FIELD,
                object_id=ctx.world.allocate_object_id(),
            )
            ctx.sector.set_object(discovered_oil)

    emit_command_execute_event(ctx)
    if removed is not None:
        emit_object_change(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            coord=ctx.coord,
            object_id=removed.object_id,
            object_type=removed.object_type,
            action=ObjectChangeAction.REMOVED,
            cause=ObjectChangeCause.COMMAND,
            before_scale=removed.scale,
            command_code=ctx.reservation.command_code,
        )
    if after_terrain != before_terrain:
        emit_terrain_change(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            coord=ctx.coord,
            before_terrain=before_terrain,
            after_terrain=after_terrain,
            cause=TerrainChangeCause.COMMAND,
            command_code=ctx.reservation.command_code,
        )
    if discovered_oil is not None:
        emit_object_change(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            coord=ctx.coord,
            object_id=discovered_oil.object_id,
            object_type=discovered_oil.object_type,
            action=ObjectChangeAction.CREATED,
            cause=ObjectChangeCause.EXCAVATION,
            command_code=ctx.reservation.command_code,
        )


def resolve_export_food_amount(
    params: CommandParamsMapping | None,
) -> int | None:
    """食料輸出の輸出量（トン）を解決する。不正時は None。"""
    if params is None or "exportAmount" not in params:
        return None
    raw_amount = params["exportAmount"]
    if not is_strict_int(raw_amount):
        return None
    if (
        raw_amount < EXPORT_FOOD_MIN_AMOUNT
        or raw_amount > EXPORT_FOOD_MAX_AMOUNT
        or raw_amount % EXPORT_FOOD_UNIT_AMOUNT != 0
    ):
        return None
    return raw_amount


def check_export_food_params(ctx: CommandExecContext) -> CheckResult:
    """食料輸出パラメータ（exportAmount）の妥当性を検証する。"""
    if resolve_export_food_amount(ctx.reservation.params) is None:
        return CheckResult(ok=False, reason=CheckReason.INVALID_PARAMS)
    return CheckResult(ok=True)


def check_export_food_stock(ctx: CommandExecContext) -> CheckResult:
    """食料輸出に必要な食料在庫が足りているか検証する。"""
    amount = resolve_export_food_amount(ctx.reservation.params)
    if amount is None:
        return CheckResult(ok=False, reason=CheckReason.INVALID_PARAMS)
    if ctx.sector.food < amount:
        return CheckResult(ok=False, reason=CheckReason.INSUFFICIENT_FOOD)
    return CheckResult(ok=True)


def execute_export_food(ctx: CommandExecContext) -> None:
    """食料輸出（食料消費・資金加算）を実行する。"""
    amount = resolve_export_food_amount(ctx.reservation.params)
    if amount is None:
        return
    funds_gained = (amount // EXPORT_FOOD_UNIT_AMOUNT) * EXPORT_FOOD_FUNDS_PER_UNIT
    ctx.sector.food -= amount
    ctx.sector.funds += funds_gained

    emit_command_execute_event(ctx)
    emit_resource_change(
        ctx.world.events,
        sector_id=ctx.sector.sector_id,
        sector_name=ctx.sector.name,
        resource_type=ResourceType.FOOD,
        delta=-amount,
        after_value=ctx.sector.food,
        cause=ResourceChangeCause.EXPORT_FOOD,
        extra_metadata={"command_code": ctx.reservation.command_code},
    )
    emit_resource_change(
        ctx.world.events,
        sector_id=ctx.sector.sector_id,
        sector_name=ctx.sector.name,
        resource_type=ResourceType.FUNDS,
        delta=funds_gained,
        after_value=ctx.sector.funds,
        cause=ResourceChangeCause.EXPORT_FOOD,
        extra_metadata={"command_code": ctx.reservation.command_code},
    )


def execute_recruit(ctx: CommandExecContext) -> None:
    """誘致活動（同ターン成長処理の誘致モード有効化）を実行する。"""
    ctx.sector.attraction_active_this_turn = True
    emit_command_execute_event(ctx)
