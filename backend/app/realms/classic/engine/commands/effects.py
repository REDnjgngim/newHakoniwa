from collections.abc import Callable

from app.core.hex import get_neighbors
from app.realms.classic.config import (
    BURIED_TREASURE_MAX_FUNDS,
    BURIED_TREASURE_MIN_FUNDS,
    BURIED_TREASURE_PERMILLE,
    PROBABILITY_DENOMINATOR,
    SHALLOW_LAW_MAX_SEA_NEIGHBORS,
)
from app.realms.classic.engine.commands.spec import CheckReason, CheckResult, CommandExecContext
from app.realms.classic.engine.state import MapObjectState
from app.realms.classic.masters.definitions import NON_LAND_TERRAINS, TerrainType


def execute_leveling(ctx: CommandExecContext) -> None:
    """整地・地ならしの主効果（オブジェクト撤去＋平地化＋着弾痕解除）。"""
    if ctx.coord is None:
        return
    ctx.sector.remove_object(ctx.coord)
    ctx.sector.set_terrain(ctx.coord, TerrainType.PLAINS, has_impact_mark=False)


def buried_treasure_effect(ctx: CommandExecContext) -> None:
    """整地の副次効果: 1%（10/1000）の確率で埋蔵金（100〜1,000 億円）を加算する。"""
    if ctx.world.rng.randint(1, PROBABILITY_DENOMINATOR) <= BURIED_TREASURE_PERMILLE:
        ctx.sector.funds += ctx.world.rng.randint(
            BURIED_TREASURE_MIN_FUNDS,
            BURIED_TREASURE_MAX_FUNDS,
        )


def execute_reclaim(ctx: CommandExecContext) -> None:
    """埋め立ての主効果（海→浅瀬、浅瀬→荒地。対象マスの油田は撤去）。"""
    if ctx.coord is None:
        return
    terrain_type = ctx.sector.get_terrain(ctx.coord).type
    ctx.sector.remove_object(ctx.coord)
    if terrain_type == TerrainType.SEA:
        ctx.sector.set_terrain(ctx.coord, TerrainType.SHALLOW)
    else:
        ctx.sector.set_terrain(ctx.coord, TerrainType.WASTELAND)


def shallow_law_effect(ctx: CommandExecContext) -> None:
    """浅瀬の法則: 浅瀬が荒地化したとき周囲の海系が 3 マス以下なら周囲の海を浅瀬化する。"""
    if ctx.coord is None:
        return
    # execute_reclaim 実行後に wasteland になった場合のみ、元地形が shallow だったと判定する
    if ctx.sector.get_terrain(ctx.coord).type != TerrainType.WASTELAND:
        return

    neighbors = get_neighbors(ctx.coord, ctx.sector.grid_bounds())
    sea_or_shallow_count = sum(
        1 for neighbor in neighbors if ctx.sector.get_terrain(neighbor).type in NON_LAND_TERRAINS
    )
    if sea_or_shallow_count <= SHALLOW_LAW_MAX_SEA_NEIGHBORS:
        for neighbor in neighbors:
            if ctx.sector.get_terrain(neighbor).type == TerrainType.SEA:
                ctx.sector.remove_object(neighbor)
                ctx.sector.set_terrain(neighbor, TerrainType.SHALLOW)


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
                MapObjectState.create_surface(ctx.coord, object_type, scale=initial_scale)
            )
            return
        existing.scale = min(max_scale, (existing.scale or 0) + upgrade_step)

    return _execute
