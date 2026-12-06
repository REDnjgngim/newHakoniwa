from collections.abc import Mapping
from uuid import uuid4

from app.realms.classic.config import (
    EXCAVATION_MIN_SCALE,
    EXCAVATION_OIL_PERMILLE_PER_UNIT,
    EXCAVATION_UNIT_COST,
    EXPORT_FOOD_FUNDS_PER_UNIT,
    EXPORT_FOOD_MAX_AMOUNT,
    EXPORT_FOOD_MIN_AMOUNT,
    EXPORT_FOOD_UNIT_AMOUNT,
    PROBABILITY_DENOMINATOR,
    SURFACE_LAYER_ID,
)
from app.realms.classic.engine.commands.spec import CheckReason, CheckResult, CommandExecContext
from app.realms.classic.engine.state import MapObjectState


def resolve_excavation_scale(
    params: Mapping[str, bool | int | float | str] | None,
) -> tuple[int, int] | None:
    """掘削の数量と消費額 (quantity, cost) を解決する。不正時は None。"""
    if params is None or "scale" not in params:
        return (1, EXCAVATION_UNIT_COST)

    raw_scale = params["scale"]
    if isinstance(raw_scale, bool) or not isinstance(raw_scale, int):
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

    terrain_type = ctx.sector.get_terrain(ctx.coord).type
    if terrain_type == "mountain":
        ctx.sector.remove_object(ctx.coord)
        ctx.sector.set_terrain(ctx.coord, "wasteland")
    elif terrain_type in ("wasteland", "plains"):
        ctx.sector.remove_object(ctx.coord)
        ctx.sector.set_terrain(ctx.coord, "shallow")
    elif terrain_type == "shallow":
        ctx.sector.remove_object(ctx.coord)
        ctx.sector.set_terrain(ctx.coord, "sea")
    elif terrain_type == "sea":
        existing = ctx.sector.get_object(ctx.coord)
        oil_chance_permille = min(
            PROBABILITY_DENOMINATOR,
            quantity * EXCAVATION_OIL_PERMILLE_PER_UNIT,
        )
        if (
            existing is None
            and ctx.world.rng.randint(1, PROBABILITY_DENOMINATOR) <= oil_chance_permille
        ):
            ctx.sector.set_object(
                MapObjectState(
                    object_id=str(uuid4()),
                    layer_id=SURFACE_LAYER_ID,
                    coord_x=ctx.coord.x,
                    coord_y=ctx.coord.y,
                    object_type="oil_field",
                    scale=None,
                    level=None,
                )
            )


def resolve_export_food_amount(
    params: Mapping[str, bool | int | float | str] | None,
) -> int | None:
    """食料輸出の輸出量（トン）を解決する。不正時は None。"""
    if params is None or "exportAmount" not in params:
        return None
    raw_amount = params["exportAmount"]
    if isinstance(raw_amount, bool) or not isinstance(raw_amount, int):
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
    ctx.sector.food -= amount
    ctx.sector.funds += (amount // EXPORT_FOOD_UNIT_AMOUNT) * EXPORT_FOOD_FUNDS_PER_UNIT


def execute_recruit(ctx: CommandExecContext) -> None:
    """誘致活動（同ターン成長処理の誘致モード有効化）を実行する。"""
    ctx.sector.attraction_active_this_turn = True
