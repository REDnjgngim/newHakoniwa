import random
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

from app.core.hex import GridBounds, OffsetCoord
from app.realms.classic.masters.cache import CachedCommandMaster


@dataclass(slots=True)
class TerrainCellState:
    """インメモリ上の地形セル状態。"""

    type: str
    has_impact_mark: bool = False


@dataclass(slots=True)
class MapObjectState:
    """インメモリ上のマップオブジェクト状態。"""

    object_id: str
    layer_id: int
    coord_x: int
    coord_y: int
    object_type: str
    scale: int | None = None
    level: int | None = None


@dataclass(slots=True)
class ReservationState:
    """インメモリ上の予約コマンド状態。"""

    command_uid: str
    command_code: str
    coord_x: int | None
    coord_y: int | None
    params: dict[str, bool | int | float | str] | None
    summary_text: str | None
    estimated_turn: int
    estimated_funds_delta: int


@dataclass(slots=True)
class SectorState:
    """インメモリ上のセクター状態。"""

    sector_id: int
    map_width: int
    map_height: int
    is_torus: bool
    rank: int
    population: int
    funds: int
    food: int
    area: int
    farm: int
    factory: int
    mine: int
    unemployed: int
    terrain_grid: list[list[TerrainCellState]]
    objects_by_coord: dict[tuple[int, int], MapObjectState] = field(default_factory=dict)
    reservations: list[ReservationState] = field(default_factory=list)
    attraction_active_this_turn: bool = False

    def grid_bounds(self) -> GridBounds:
        """セクターのグリッド境界情報を返す。"""
        return GridBounds(
            width=self.map_width,
            height=self.map_height,
            is_torus=self.is_torus,
        )

    def is_valid_coord(self, coord: OffsetCoord) -> bool:
        """座標がマップ範囲内かどうかを判定する。"""
        return 0 <= coord.x < self.map_width and 0 <= coord.y < self.map_height

    def get_terrain(self, coord: OffsetCoord) -> TerrainCellState:
        """指定座標の地形セルを取得する。"""
        return self.terrain_grid[coord.y][coord.x]

    def set_terrain(
        self,
        coord: OffsetCoord,
        terrain_type: str,
        *,
        has_impact_mark: bool = False,
    ) -> None:
        """指定座標の地形セルを更新する。"""
        self.terrain_grid[coord.y][coord.x] = TerrainCellState(
            type=terrain_type,
            has_impact_mark=has_impact_mark,
        )

    def get_object(self, coord: OffsetCoord) -> MapObjectState | None:
        """指定座標の地表オブジェクトを取得する。"""
        return self.objects_by_coord.get((coord.x, coord.y))

    def set_object(self, obj: MapObjectState) -> None:
        """指定座標に地表オブジェクトを配置・上書きする。"""
        self.objects_by_coord[(obj.coord_x, obj.coord_y)] = obj

    def remove_object(self, coord: OffsetCoord) -> MapObjectState | None:
        """指定座標の地表オブジェクトを撤去して返す。"""
        return self.objects_by_coord.pop((coord.x, coord.y), None)

    def recalculate_stats(self) -> None:
        """現在の地形とオブジェクトから面積・人口・各職場規模・失業人数を再集計する。"""
        self.area = sum(
            1 for row in self.terrain_grid for cell in row if cell.type not in ("sea", "shallow")
        )
        population = 0
        farm = 0
        factory = 0
        mine = 0
        for obj in self.objects_by_coord.values():
            scale = obj.scale or 0
            if obj.object_type == "town":
                population += scale
            elif obj.object_type == "farm":
                farm += scale
            elif obj.object_type == "factory":
                factory += scale
            elif obj.object_type == "mine":
                mine += scale

        self.population = population
        self.farm = farm
        self.factory = factory
        self.mine = mine
        self.unemployed = max(0, population - (farm + factory + mine))


@dataclass(slots=True)
class ClassicWorldState:
    """クラシック箱庭ターン処理のワールド実行コンテキスト。"""

    global_turn: int
    next_turn_at: datetime
    now: datetime
    sectors: dict[int, SectorState]
    command_masters: Mapping[str, CachedCommandMaster]
    rng: random.Random
