from collections.abc import Sequence

from app.core.hex import OffsetCoord
from app.realms.classic.engine.commands import (
    CommandExecContext,
    CommandSpec,
    evaluate_command,
    execute_command,
    get_command_spec,
)
from app.realms.classic.engine.state import ClassicWorldState, ReservationState, SectorState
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


def _execute_normal_command(
    spec: CommandSpec,
    ctx: CommandExecContext,
    sector: SectorState,
) -> bool:
    result = evaluate_command(spec, ctx)
    if not result.ok:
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
) -> None:
    # FAST コマンドは同一ターン内で連続消化する
    stack_count = _resolve_stack_count(ctx.reservation.params) if spec.is_stackable else 1
    for _ in range(stack_count):
        result = evaluate_command(spec, ctx)
        if not result.ok:
            break
        execute_command(spec, ctx)

    sector.reservations.pop(0)


def _execute_sector_commands(world: ClassicWorldState, sector: SectorState) -> None:
    while sector.reservations:
        reservation = sector.reservations[0]
        master = world.command_masters.get(reservation.command_code)
        spec = get_command_spec(reservation.command_code)
        if master is None or spec is None or not spec.is_supported:
            sector.reservations.pop(0)
            continue

        coord = (
            OffsetCoord(x=reservation.coord_x, y=reservation.coord_y)
            if reservation.coord_x is not None and reservation.coord_y is not None
            else None
        )
        ctx = CommandExecContext(
            world=world,
            sector=sector,
            reservation=reservation,
            coord=coord,
            cost=master.cost,
        )

        if master.command_type == CommandType.NORMAL:
            if _execute_normal_command(spec, ctx, sector):
                break
            continue

        _execute_fast_command(spec, ctx, sector)


def execute_commands_stage(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """各セクターの予約コマンドを先頭から評価・実行する。"""
    execution_order = resolve_execution_order(world, sector_ids)

    for sector_id in execution_order:
        _execute_sector_commands(world, world.sectors[sector_id])
