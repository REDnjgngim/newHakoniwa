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
from app.realms.classic.masters.definitions import NON_LAND_TERRAINS, TerrainType


def execute_leveling(ctx: CommandExecContext) -> None:
    """整地・地ならしの主効果（オブジェクト撤去＋平地化＋着弾痕解除）。"""
    if ctx.coord is None:
        return
    before_cell = ctx.sector.get_terrain(ctx.coord)
    before_terrain = before_cell.type
    had_impact_mark = before_cell.has_impact_mark
    removed = ctx.sector.remove_object(ctx.coord)
    ctx.sector.set_terrain(ctx.coord, TerrainType.PLAINS, has_impact_mark=False)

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
    if before_terrain != TerrainType.PLAINS or had_impact_mark:
        emit_terrain_change(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            coord=ctx.coord,
            before_terrain=before_terrain,
            after_terrain=TerrainType.PLAINS,
            cause=TerrainChangeCause.COMMAND,
            command_code=ctx.reservation.command_code,
        )


def buried_treasure_effect(ctx: CommandExecContext) -> None:
    """整地の副次効果: 1%（10/1000）の確率で埋蔵金（100〜1,000 億円）を加算する。"""
    if ctx.world.rng.randint(1, PROBABILITY_DENOMINATOR) <= BURIED_TREASURE_PERMILLE:
        amount = ctx.world.rng.randint(
            BURIED_TREASURE_MIN_FUNDS,
            BURIED_TREASURE_MAX_FUNDS,
        )
        ctx.sector.funds += amount
        emit_resource_change(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            resource_type=ResourceType.FUNDS,
            delta=amount,
            after_value=ctx.sector.funds,
            cause=ResourceChangeCause.BURIED_TREASURE,
            coord=ctx.coord,
            extra_metadata={"command_code": ctx.reservation.command_code},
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
                if removed is not None:
                    emit_object_change(
                        ctx.world.events,
                        sector_id=ctx.sector.sector_id,
                        sector_name=ctx.sector.name,
                        coord=neighbor,
                        object_id=removed.object_id,
                        object_type=removed.object_type,
                        action=ObjectChangeAction.REMOVED,
                        cause=ObjectChangeCause.SHALLOW_RULE,
                        before_scale=removed.scale,
                        command_code=ctx.reservation.command_code,
                    )
                emit_terrain_change(
                    ctx.world.events,
                    sector_id=ctx.sector.sector_id,
                    sector_name=ctx.sector.name,
                    coord=neighbor,
                    before_terrain=TerrainType.SEA,
                    after_terrain=TerrainType.SHALLOW,
                    cause=TerrainChangeCause.SHALLOW_RULE,
                    command_code=ctx.reservation.command_code,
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
        emit_command_execute_event(ctx)
        if existing is not None and existing.object_type == object_type:
            before_scale = existing.scale or 0
            existing.scale = min(max_scale, before_scale + upgrade_step)
            emit_object_change(
                ctx.world.events,
                sector_id=ctx.sector.sector_id,
                sector_name=ctx.sector.name,
                coord=ctx.coord,
                object_id=existing.object_id,
                object_type=existing.object_type,
                action=ObjectChangeAction.UPDATED,
                cause=ObjectChangeCause.COMMAND,
                before_scale=before_scale,
                after_scale=existing.scale,
                command_code=ctx.reservation.command_code,
            )
            return

        if existing is not None:
            removed = ctx.sector.remove_object(ctx.coord)
            target = removed if removed is not None else existing
            emit_object_change(
                ctx.world.events,
                sector_id=ctx.sector.sector_id,
                sector_name=ctx.sector.name,
                coord=ctx.coord,
                object_id=target.object_id,
                object_type=target.object_type,
                action=ObjectChangeAction.REMOVED,
                cause=ObjectChangeCause.COMMAND,
                before_scale=target.scale,
                command_code=ctx.reservation.command_code,
            )

        created = MapObjectState.create_surface(
            ctx.coord,
            object_type,
            object_id=ctx.world.allocate_object_id(),
            scale=initial_scale,
        )
        ctx.sector.set_object(created)
        emit_object_change(
            ctx.world.events,
            sector_id=ctx.sector.sector_id,
            sector_name=ctx.sector.name,
            coord=ctx.coord,
            object_id=created.object_id,
            object_type=created.object_type,
            action=ObjectChangeAction.CREATED,
            cause=ObjectChangeCause.COMMAND,
            after_scale=created.scale,
            command_code=ctx.reservation.command_code,
        )

    return _execute
