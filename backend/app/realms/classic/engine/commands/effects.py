from collections.abc import Callable
from uuid import uuid4

from app.core.hex import get_neighbors
from app.realms.classic.config import (
    BURIED_TREASURE_PERMILLE,
    PROBABILITY_DENOMINATOR,
    SURFACE_LAYER_ID,
)
from app.realms.classic.engine.commands.spec import CheckReason, CheckResult, CommandExecContext
from app.realms.classic.engine.state import MapObjectState


def execute_leveling(ctx: CommandExecContext) -> None:
    """整地・地ならしの主効果（オブジェクト撤去＋平地化＋着弾痕解除）。"""
    if ctx.coord is None:
        return
    ctx.sector.remove_object(ctx.coord)
    ctx.sector.set_terrain(ctx.coord, "plains", has_impact_mark=False)


def buried_treasure_effect(ctx: CommandExecContext) -> None:
    """整地の副次効果: 1%（10/1000）の確率で埋蔵金（100〜1,000 億円）を加算する。"""
    if ctx.world.rng.randint(1, PROBABILITY_DENOMINATOR) <= BURIED_TREASURE_PERMILLE:
        ctx.sector.funds += ctx.world.rng.randint(100, 1000)


def execute_reclaim(ctx: CommandExecContext) -> None:
    """埋め立ての主効果（海→浅瀬、浅瀬→荒地。対象マスの油田は撤去）。"""
    if ctx.coord is None:
        return
    terrain_type = ctx.sector.get_terrain(ctx.coord).type
    ctx.sector.remove_object(ctx.coord)
    if terrain_type == "sea":
        ctx.sector.set_terrain(ctx.coord, "shallow")
    else:
        ctx.sector.set_terrain(ctx.coord, "wasteland")


def shallow_law_effect(ctx: CommandExecContext) -> None:
    """浅瀬の法則: 浅瀬が荒地化したとき周囲の海系が 3 マス以下なら周囲の海を浅瀬化する。"""
    if ctx.coord is None:
        return
    # execute_reclaim 実行後に wasteland になった場合のみ、元地形が shallow だったと判定する
    if ctx.sector.get_terrain(ctx.coord).type != "wasteland":
        return

    neighbors = get_neighbors(ctx.coord, ctx.sector.grid_bounds())
    sea_or_shallow_count = sum(
        1 for neighbor in neighbors if ctx.sector.get_terrain(neighbor).type in ("sea", "shallow")
    )
    if sea_or_shallow_count <= 3:
        for neighbor in neighbors:
            if ctx.sector.get_terrain(neighbor).type == "sea":
                ctx.sector.remove_object(neighbor)
                ctx.sector.set_terrain(neighbor, "shallow")


def make_facility_check(
    object_type: str,
    max_scale: int,
) -> Callable[[CommandExecContext], CheckResult]:
    """施設オブジェクトの上限到達チェック関数を生成する。"""

    def _check(ctx: CommandExecContext) -> CheckResult:
        if ctx.coord is None:
            return CheckResult(ok=False, reason=CheckReason.INVALID_PARAMS)
        existing = ctx.sector.get_object(ctx.coord)
        if (
            existing is not None
            and existing.object_type == object_type
            and (existing.scale or 0) >= max_scale
        ):
            return CheckResult(ok=False, reason=CheckReason.MAX_SCALE_REACHED)
        return CheckResult(ok=True)

    return _check


def make_facility_executor(
    object_type: str,
    initial_scale: int,
    upgrade_step: int,
    max_scale: int,
) -> Callable[[CommandExecContext], None]:
    """施設オブジェクトの新規作成または規模加算を行う実行関数を生成する。"""

    def _execute(ctx: CommandExecContext) -> None:
        if ctx.coord is None:
            return
        existing = ctx.sector.get_object(ctx.coord)
        if existing is None:
            ctx.sector.set_object(
                MapObjectState(
                    object_id=str(uuid4()),
                    layer_id=SURFACE_LAYER_ID,
                    coord_x=ctx.coord.x,
                    coord_y=ctx.coord.y,
                    object_type=object_type,
                    scale=initial_scale,
                    level=None,
                )
            )
            return
        existing.scale = min(max_scale, (existing.scale or 0) + upgrade_step)

    return _execute
