from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from app.core.hex import OffsetCoord
from app.realms.classic.engine.state import ClassicWorldState, ReservationState, SectorState
from app.realms.classic.logs.formatter import emit_command_executed


class CheckReason(StrEnum):
    """コマンド実行前チェックの失敗理由コード。"""

    UNSUPPORTED_COMMAND = "unsupported_command"
    INSUFFICIENT_FUNDS = "insufficient_funds"
    INVALID_TERRAIN = "invalid_terrain"
    INVALID_OBJECT = "invalid_object"
    MAX_SCALE_REACHED = "max_scale_reached"
    INSUFFICIENT_FOOD = "insufficient_food"
    INVALID_PARAMS = "invalid_params"


@dataclass(frozen=True, slots=True)
class CheckResult:
    """コマンド実行前チェック結果。"""

    ok: bool
    reason: CheckReason | None = None


@dataclass(slots=True)
class CommandExecContext:
    """コマンド検証・実行時に渡されるコンテキスト。"""

    world: ClassicWorldState
    sector: SectorState
    reservation: ReservationState
    coord: OffsetCoord | None
    cost: int


@dataclass(frozen=True, slots=True)
class CommandSpec:
    """コマンドの検証条件・実行処理・副次効果をまとめた仕様定義。"""

    command_code: str
    is_supported: bool = True
    requires_coordinate: bool = True
    is_stackable: bool = True
    allowed_terrains: frozenset[str] | None = None
    allowed_objects: frozenset[str] | None = None
    requires_no_object: bool = False
    param_check: Callable[[CommandExecContext], CheckResult] | None = None
    cost_resolver: Callable[[CommandExecContext], int] | None = None
    custom_check: Callable[[CommandExecContext], CheckResult] | None = None
    execute: Callable[[CommandExecContext], None] | None = None
    side_effects: tuple[Callable[[CommandExecContext], None], ...] = ()


def resolve_effective_cost(spec: CommandSpec, ctx: CommandExecContext) -> int:
    """コマンドの実際の消費資金を解決する。"""
    if spec.cost_resolver is not None:
        return spec.cost_resolver(ctx)
    return ctx.cost


def evaluate_command(spec: CommandSpec, ctx: CommandExecContext) -> CheckResult:
    """コマンドが現在状態で実行可能かを共通手順で判定する。"""
    if not spec.is_supported or spec.execute is None:
        return CheckResult(ok=False, reason=CheckReason.UNSUPPORTED_COMMAND)

    if spec.requires_coordinate and (ctx.coord is None or not ctx.sector.is_valid_coord(ctx.coord)):
        return CheckResult(ok=False, reason=CheckReason.INVALID_PARAMS)

    if spec.param_check is not None:
        param_result = spec.param_check(ctx)
        if not param_result.ok:
            return param_result

    effective_cost = resolve_effective_cost(spec, ctx)
    if ctx.sector.funds < effective_cost:
        return CheckResult(ok=False, reason=CheckReason.INSUFFICIENT_FUNDS)

    if ctx.coord is not None:
        if spec.allowed_terrains is not None:
            terrain_type = ctx.sector.get_terrain(ctx.coord).type
            if terrain_type not in spec.allowed_terrains:
                return CheckResult(ok=False, reason=CheckReason.INVALID_TERRAIN)

        existing_obj = ctx.sector.get_object(ctx.coord)
        if spec.requires_no_object and existing_obj is not None:
            return CheckResult(ok=False, reason=CheckReason.INVALID_OBJECT)
        if (
            spec.allowed_objects is not None
            and existing_obj is not None
            and existing_obj.object_type not in spec.allowed_objects
        ):
            return CheckResult(ok=False, reason=CheckReason.INVALID_OBJECT)

    if spec.custom_check is not None:
        custom_result = spec.custom_check(ctx)
        if not custom_result.ok:
            return custom_result

    return CheckResult(ok=True)


def emit_executed_event(
    ctx: CommandExecContext,
    *,
    object_id: str | None = None,
    object_type: str | None = None,
    removed_object_id: str | None = None,
    removed_object_type: str | None = None,
    before_terrain: str | None = None,
    after_terrain: str | None = None,
    before_scale: int | None = None,
    after_scale: int | None = None,
    extra_metadata: Mapping[str, object] | None = None,
) -> None:
    """実行コンテキストからコマンド成功イベントを発行する。"""
    command_code = ctx.reservation.command_code
    master = ctx.world.command_masters.get(command_code)
    command_name = master.name if master is not None else None
    command_type = str(master.command_type) if master is not None else ""
    params: dict[str, object] | None = (
        dict(ctx.reservation.params) if ctx.reservation.params is not None else None
    )
    emit_command_executed(
        ctx.world.events,
        sector_id=ctx.sector.sector_id,
        sector_name=ctx.sector.name,
        command_code=command_code,
        command_name=command_name,
        command_type=command_type,
        cost=ctx.cost,
        coord=ctx.coord,
        params=params,
        object_id=object_id,
        object_type=object_type,
        removed_object_id=removed_object_id,
        removed_object_type=removed_object_type,
        before_terrain=before_terrain,
        after_terrain=after_terrain,
        before_scale=before_scale,
        after_scale=after_scale,
        extra_metadata=extra_metadata,
    )


def execute_command(spec: CommandSpec, ctx: CommandExecContext) -> None:
    """コマンドのコスト差し引き・主効果・副次効果を順に実行する。"""
    if spec.execute is None:
        raise ValueError(f"未実装のコマンドです: {spec.command_code}")

    effective_cost = resolve_effective_cost(spec, ctx)
    ctx.sector.funds -= effective_cost
    # FAST 連続実行などで ctx が再利用されるため、実行終了後に元の cost を復元する
    original_cost = ctx.cost
    ctx.cost = effective_cost
    try:
        spec.execute(ctx)
        for side_effect in spec.side_effects:
            side_effect(ctx)
    finally:
        ctx.cost = original_cost
