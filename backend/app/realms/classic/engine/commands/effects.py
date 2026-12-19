from collections.abc import Callable

from app.core.hex import get_neighbors
from app.realms.classic.config import (
    BURIED_TREASURE_MAX_FUNDS,
    BURIED_TREASURE_MIN_FUNDS,
    BURIED_TREASURE_PERMILLE,
    PROBABILITY_DENOMINATOR,
    SHALLOW_LAW_MAX_SEA_NEIGHBORS,
)
from app.realms.classic.engine.commands.spec import (
    CheckReason,
    CheckResult,
    CommandExecContext,
    emit_executed_event,
)
from app.realms.classic.engine.state import MapObjectState
from app.realms.classic.logs.events import TerrainChangeCause
from app.realms.classic.logs.formatter import emit_buried_treasure, emit_terrain_change
from app.realms.classic.masters.definitions import NON_LAND_TERRAINS, TerrainType


def execute_leveling(ctx: CommandExecContext) -> None:
    """整地・地ならしの主効果（オブジェクト撤去＋平地化＋着弾痕解除）。"""
    if ctx.coord is None:
        return
    before_terrain = ctx.sector.get_terrain(ctx.coord).type
    removed = ctx.sector.remove_object(ctx.coord)
    ctx.sector.set_terrain(ctx.coord, TerrainType.PLAINS, has_impact_mark=False)
    emit_executed_event(
        ctx,
        before_terrain=before_terrain,
        after_terrain=TerrainType.PLAINS,
        removed_object_id=removed.object_id if removed is not None else None,
        removed_object_type=removed.object_type if removed is not None else None,
    )


def buried_treasure_effect(ctx: CommandExecContext) -> None:
    """整地の副次効果: 1%（10/1000）の確率で埋蔵金（100〜1,000 億円）を加算する。"""
    if ctx.world.rng.randint(1, PROBABILITY_DENOMINATOR) <= BURIED_TREASURE_PERMILLE:
        amount = ctx.world.rng.randint(
            BURIED_TREASURE_MIN_FUNDS,
            BURIED_TREASURE_MAX_FUNDS,
        )
        ctx.sector.funds += amount
        emit_buried_treasure(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            command_code=ctx.reservation.command_code,
            amount=amount,
            coord=ctx.coord,
        )


def execute_reclaim(ctx: CommandExecContext) -> None:
    """埋め立ての主効果（海→浅瀬、浅瀬→荒地。対象マスの油田は撤去）。"""
    if ctx.coord is None:
        return
    before_terrain = ctx.sector.get_terrain(ctx.coord).type
    removed = ctx.sector.remove_object(ctx.coord)
    after_terrain = (
        TerrainType.SHALLOW if before_terrain == TerrainType.SEA else TerrainType.WASTELAND
    )
    ctx.sector.set_terrain(ctx.coord, after_terrain)
    emit_executed_event(
        ctx,
        before_terrain=before_terrain,
        after_terrain=after_terrain,
        removed_object_id=removed.object_id if removed is not None else None,
        removed_object_type=removed.object_type if removed is not None else None,
    )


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
                removed = ctx.sector.remove_object(neighbor)
                ctx.sector.set_terrain(neighbor, TerrainType.SHALLOW)
                emit_terrain_change(
                    ctx.world.events,
                    sector_id=ctx.sector.sector_id,
                    sector_name=ctx.sector.name,
                    coord=neighbor,
                    before_terrain=TerrainType.SEA,
                    after_terrain=TerrainType.SHALLOW,
                    cause=TerrainChangeCause.SHALLOW_RULE,
                    removed_object_id=removed.object_id if removed is not None else None,
                    removed_object_type=removed.object_type if removed is not None else None,
                )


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
            created = MapObjectState.create_surface(ctx.coord, object_type, scale=initial_scale)
            ctx.sector.set_object(created)
            emit_executed_event(
                ctx,
                object_id=created.object_id,
                object_type=created.object_type,
                before_scale=None,
                after_scale=created.scale,
            )
            return
        before_scale = existing.scale or 0
        existing.scale = min(max_scale, before_scale + upgrade_step)
        emit_executed_event(
            ctx,
            object_id=existing.object_id,
            object_type=existing.object_type,
            before_scale=before_scale,
            after_scale=existing.scale,
        )

    return _execute
