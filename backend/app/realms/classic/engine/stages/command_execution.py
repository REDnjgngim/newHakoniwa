from collections.abc import Sequence

from app.core.hex import OffsetCoord
from app.realms.classic.engine.commands import (
    CheckReason,
    CommandExecContext,
    CommandSpec,
    evaluate_command,
    execute_command,
    get_command_spec,
)
from app.realms.classic.engine.state import ClassicWorldState, ReservationState, SectorState
from app.realms.classic.logs.formatter import emit_command_skipped
from app.realms.classic.masters.cache import CachedCommandMaster
from app.realms.classic.masters.definitions import CommandType
from app.realms.classic.types import CommandParamsMapping, is_strict_int


def resolve_execution_order(world: ClassicWorldState, sector_ids: Sequence[int]) -> list[int]:
    """コマンド実行フェーズにおけるセクター実行順を決定するフック。"""
    ordered = list(sector_ids)
    world.rng.shuffle(ordered)
    return ordered


def _resolve_stack_count(params: CommandParamsMapping | None) -> int:
    if params is None or "stackCount" not in params:
        return 1
    raw = params["stackCount"]
    if not is_strict_int(raw) or raw < 1:
        return 1
    return raw


def _decrement_stack_count(reservation: ReservationState, current_stack: int) -> None:
    next_stack = current_stack - 1
    if reservation.params is None:
        return
    updated_params = dict(reservation.params)
    if next_stack <= 1:
        updated_params.pop("stackCount", None)
    else:
        updated_params["stackCount"] = next_stack
    reservation.params = updated_params or None


def _emit_skipped(
    world: ClassicWorldState,
    sector: SectorState,
    reservation: ReservationState,
    master: CachedCommandMaster | None,
    coord: OffsetCoord | None,
    reason: CheckReason | None,
) -> None:
    emit_command_skipped(
        world.events,
        sector_id=sector.sector_id,
        sector_name=sector.name,
        command_code=reservation.command_code,
        reason=str(reason or CheckReason.INVALID_PARAMS),
        command_name=master.name if master is not None else None,
        command_type=str(master.command_type) if master is not None else None,
        coord=coord,
    )


def _execute_normal_command(
    spec: CommandSpec,
    ctx: CommandExecContext,
    sector: SectorState,
    master: CachedCommandMaster,
) -> bool:
    result = evaluate_command(spec, ctx)
    if not result.ok:
        _emit_skipped(ctx.world, sector, ctx.reservation, master, ctx.coord, result.reason)
        sector.reservations.pop(0)
        return False

    execute_command(spec, ctx)
    stack_count = _resolve_stack_count(ctx.reservation.params)
    if stack_count > 1:
        _decrement_stack_count(ctx.reservation, stack_count)
    else:
        sector.reservations.pop(0)
    return True


def _execute_fast_command(
    spec: CommandSpec,
    ctx: CommandExecContext,
    sector: SectorState,
    master: CachedCommandMaster,
) -> None:
    # FAST コマンドは同一ターン内で連続消化する
    stack_count = _resolve_stack_count(ctx.reservation.params) if spec.is_stackable else 1
    for _ in range(stack_count):
        result = evaluate_command(spec, ctx)
        if not result.ok:
            _emit_skipped(ctx.world, sector, ctx.reservation, master, ctx.coord, result.reason)
            break
        execute_command(spec, ctx)

    sector.reservations.pop(0)


def _execute_sector_commands(world: ClassicWorldState, sector: SectorState) -> None:
    while sector.reservations:
        reservation = sector.reservations[0]
        master = world.command_masters.get(reservation.command_code)
        spec = get_command_spec(reservation.command_code)
        coord = (
            OffsetCoord(x=reservation.coord_x, y=reservation.coord_y)
            if reservation.coord_x is not None and reservation.coord_y is not None
            else None
        )
        with world.events.action_scope():
            if master is None or spec is None or not spec.is_supported:
                _emit_skipped(
                    world,
                    sector,
                    reservation,
                    master,
                    coord,
                    CheckReason.UNSUPPORTED_COMMAND,
                )
                sector.reservations.pop(0)
                continue

            ctx = CommandExecContext(
                world=world,
                sector=sector,
                reservation=reservation,
                coord=coord,
                cost=master.cost,
            )

            if master.command_type == CommandType.NORMAL:
                if _execute_normal_command(spec, ctx, sector, master):
                    break
                continue

            _execute_fast_command(spec, ctx, sector, master)


def execute_commands_stage(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """各セクターの予約コマンドを先頭から評価・実行する。"""
    execution_order = resolve_execution_order(world, sector_ids)

    for sector_id in execution_order:
        _execute_sector_commands(world, world.sectors[sector_id])
