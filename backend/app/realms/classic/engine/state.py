import random
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

from app.core.events import EventCollector
from app.core.hex import GridBounds, OffsetCoord
from app.realms.classic.config import SURFACE_LAYER_ID
from app.realms.classic.masters.cache import CachedCommandMaster
from app.realms.classic.masters.definitions import NON_LAND_TERRAINS, ObjectType
from app.realms.classic.types import CommandParams


@dataclass(slots=True)
class TerrainCellState:
    """インメモリ上の地形セル状態。"""

    type: str
    has_impact_mark: bool = False


@dataclass(slots=True)
class MapObjectState:
    """インメモリ上のマップオブジェクト状態。"""

    object_id: int
    layer_id: int
    coord_x: int
    coord_y: int
    object_type: str
    scale: int | None = None
    level: int | None = None

    @classmethod
    def create_surface(
        cls,
        coord: OffsetCoord,
        object_type: ObjectType | str,
        *,
        object_id: int,
        scale: int | None = None,
        level: int | None = None,
    ) -> "MapObjectState":
        """地表レイヤー上に新しいマップオブジェクト状態を生成する。"""
        return cls(
            object_id=object_id,
            layer_id=SURFACE_LAYER_ID,
            coord_x=coord.x,
            coord_y=coord.y,
            object_type=str(object_type),
            scale=scale,
            level=level,
        )


@dataclass(slots=True)
class ReservationState:
    """インメモリ上の予約コマンド状態。"""

    command_uid: str
    command_code: str
    coord_x: int | None
    coord_y: int | None
    params: CommandParams | None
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
    name: str = ""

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
            1 for row in self.terrain_grid for cell in row if cell.type not in NON_LAND_TERRAINS
        )
        population = 0
        farm = 0
        factory = 0
        mine = 0
        for obj in self.objects_by_coord.values():
            scale = obj.scale or 0
            if obj.object_type == ObjectType.TOWN:
                population += scale
            elif obj.object_type == ObjectType.FARM:
                farm += scale
            elif obj.object_type == ObjectType.FACTORY:
                factory += scale
            elif obj.object_type == ObjectType.MINE:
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
    events: EventCollector = field(default_factory=EventCollector)
    next_object_id: int = 1

    def allocate_object_id(self) -> int:
        """新しいオブジェクト ID を連番採番して返す。"""
        allocated = self.next_object_id
        self.next_object_id += 1
        return allocated
