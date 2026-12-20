import random
from collections.abc import Sequence
from datetime import UTC, datetime

from app.core.hex import OffsetCoord
from app.realms.classic.config import PROBABILITY_DENOMINATOR
from app.realms.classic.engine.commands import CommandExecContext
from app.realms.classic.engine.state import (
    ClassicWorldState,
    ReservationState,
    SectorState,
    TerrainCellState,
)
from app.realms.classic.masters.cache import CachedCommandMaster
from app.realms.classic.masters.definitions import COMMAND_MASTERS, TerrainType
from app.realms.classic.types import CommandParamsMapping

DEFAULT_TEST_NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)


def make_command_masters() -> dict[str, CachedCommandMaster]:
    """テスト用のクラシック箱庭コマンドマスタ辞書を生成する。"""
    return {
        row["command_code"]: CachedCommandMaster(
            command_code=row["command_code"],
            name=row["name"],
            command_type=row["command_type"],
            has_coordinate=row["has_coordinate"],
            cost=row["cost"],
        )
        for row in COMMAND_MASTERS
    }


def make_sector(
    sector_id: int = 1,
    *,
    width: int = 4,
    height: int = 4,
    is_torus: bool = False,
    default_terrain: TerrainType | str = TerrainType.PLAINS,
    rank: int = 1,
    population: int = 0,
    funds: int = 1000,
    food: int = 10000,
    area: int | None = None,
    farm: int = 0,
    factory: int = 0,
    mine: int = 0,
    name: str = "テスト島",
) -> SectorState:
    """テスト用のセクター状態を生成する。"""
    terrain_type = str(default_terrain)
    resolved_area = width * height if area is None else area
    return SectorState(
        sector_id=sector_id,
        map_width=width,
        map_height=height,
        is_torus=is_torus,
        rank=rank,
        population=population,
        funds=funds,
        food=food,
        area=resolved_area,
        farm=farm,
        factory=factory,
        mine=mine,
        unemployed=max(0, population - (farm + factory + mine)),
        terrain_grid=[
            [TerrainCellState(type=terrain_type) for _ in range(width)] for _ in range(height)
        ],
        name=name,
    )


def make_world(
    sectors: Sequence[SectorState],
    *,
    global_turn: int = 10,
    now: datetime = DEFAULT_TEST_NOW,
    seed: int = 1,
) -> ClassicWorldState:
    """テスト用のワールド状態を生成する。"""
    return ClassicWorldState(
        global_turn=global_turn,
        next_turn_at=now,
        now=now,
        sectors={sector.sector_id: sector for sector in sectors},
        command_masters=make_command_masters(),
        rng=random.Random(seed),
    )


def make_reservation(
    command_uid: str,
    command_code: str,
    coord: OffsetCoord | None = None,
    *,
    coord_x: int | None = None,
    coord_y: int | None = None,
    params: CommandParamsMapping | None = None,
    summary_text: str | None = None,
    estimated_turn: int = 1,
    estimated_funds_delta: int = 0,
) -> ReservationState:
    """テスト用のコマンド予約状態を生成する。"""
    resolved_x = coord.x if coord is not None else coord_x
    resolved_y = coord.y if coord is not None else coord_y
    return ReservationState(
        command_uid=command_uid,
        command_code=command_code,
        coord_x=resolved_x,
        coord_y=resolved_y,
        params=dict(params) if params is not None else None,
        summary_text=summary_text,
        estimated_turn=estimated_turn,
        estimated_funds_delta=estimated_funds_delta,
    )


def make_command_context(
    world: ClassicWorldState,
    sector: SectorState,
    command_code: str,
    coord: OffsetCoord | None = None,
    params: CommandParamsMapping | None = None,
) -> CommandExecContext:
    """テスト用のコマンド実行コンテキストを生成する。"""
    master = world.command_masters[command_code]
    reservation = make_reservation(
        command_uid=f"uid-{command_code}",
        command_code=command_code,
        coord=coord,
        params=params,
        estimated_turn=1,
        estimated_funds_delta=-master.cost,
    )
    return CommandExecContext(
        world=world,
        sector=sector,
        reservation=reservation,
        coord=coord,
        cost=master.cost,
    )


def find_seed_for_roll(max_permille: int, *, should_hit: bool) -> int:
    """千分率判定で指定結果を得る決定論的な乱数シードを探索する。"""
    for candidate_seed in range(10000):
        rng = random.Random(candidate_seed)
        roll = rng.randint(1, PROBABILITY_DENOMINATOR)
        if should_hit and roll <= max_permille:
            return candidate_seed
        if not should_hit and roll > max_permille:
            return candidate_seed
    raise AssertionError("適切なテスト用乱数シードが見つかりませんでした")
