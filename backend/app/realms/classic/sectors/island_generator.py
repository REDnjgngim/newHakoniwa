import random
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.hex import GridBounds, OffsetCoord, get_neighbors
from app.realms.classic.config import (
    DEFAULT_ISLAND_NAME,
    DEFAULT_MAP_HEIGHT,
    DEFAULT_MAP_WIDTH,
    INITIAL_FOOD,
    INITIAL_FUNDS,
    NEW_ISLAND_CORE_SIZE,
    NEW_ISLAND_GROWTH_AREA_SIZE,
    NEW_ISLAND_MAX_AREA,
    NEW_ISLAND_MIN_AREA,
    NEW_ISLAND_MOUNTAIN_COUNT,
    NEW_ISLAND_PLAINS_CHANCE_NEIGHBORS,
    NEW_ISLAND_PLAINS_GUARANTEED_NEIGHBORS,
    NEW_ISLAND_PLAINS_PERMILLE,
    NEW_ISLAND_SHALLOW_PERMILLE,
    NEW_ISLAND_TOWN_COUNT,
    NEW_ISLAND_TOWN_SCALE,
    NEW_ISLAND_WOODS_COUNT,
    NEW_ISLAND_WOODS_SCALE,
    PROBABILITY_DENOMINATOR,
    SURFACE_LAYER_ID,
)
from app.realms.classic.masters.definitions import (
    NON_LAND_TERRAINS,
    ObjectType,
    TerrainType,
)
from app.realms.classic.objects.models import ClassicMapObject
from app.realms.classic.sectors.models import ClassicSector


@dataclass(frozen=True, slots=True)
class GeneratedMapObject:
    """新規島生成で配置される地表オブジェクト定義。"""

    coord_x: int
    coord_y: int
    layer_id: int
    object_type: str
    scale: int | None = None
    level: int | None = None


@dataclass(frozen=True, slots=True)
class GeneratedIsland:
    """新規島生成結果（DB 永続化前の値オブジェクト）。"""

    map_width: int
    map_height: int
    is_torus: bool
    terrain_grid: list[list[dict[str, object]]]
    objects: list[GeneratedMapObject]
    name: str | None
    rank: int
    population: int
    funds: int
    food: int
    area: int
    farm: int
    factory: int
    mine: int
    unemployed: int


def _sort_coords(coords: set[OffsetCoord]) -> list[OffsetCoord]:
    return sorted(coords, key=lambda c: (c.y, c.x))


def _count_land_neighbors(
    coord: OffsetCoord,
    land_coords: set[OffsetCoord],
    bounds: GridBounds,
) -> int:
    return sum(1 for neighbor in get_neighbors(coord, bounds) if neighbor in land_coords)


def _build_core_and_growth_areas(
    map_width: int,
    map_height: int,
) -> tuple[list[OffsetCoord], set[OffsetCoord]]:
    center_x = map_width // 2 - 1
    center_y = map_height // 2 - 1

    core_x_start = center_x - (NEW_ISLAND_CORE_SIZE // 2 - 1)
    core_y_start = center_y - (NEW_ISLAND_CORE_SIZE // 2 - 1)
    core_coords: list[OffsetCoord] = [
        OffsetCoord(x=x, y=y)
        for y in range(core_y_start, core_y_start + NEW_ISLAND_CORE_SIZE)
        for x in range(core_x_start, core_x_start + NEW_ISLAND_CORE_SIZE)
    ]

    growth_x_start = center_x - (NEW_ISLAND_GROWTH_AREA_SIZE // 2 - 1)
    growth_y_start = center_y - (NEW_ISLAND_GROWTH_AREA_SIZE // 2 - 1)
    growth_box: set[OffsetCoord] = {
        OffsetCoord(x=x, y=y)
        for y in range(growth_y_start, growth_y_start + NEW_ISLAND_GROWTH_AREA_SIZE)
        for x in range(growth_x_start, growth_x_start + NEW_ISLAND_GROWTH_AREA_SIZE)
    }
    return core_coords, growth_box


def _grow_land_coords(
    core_coords: list[OffsetCoord],
    growth_box: set[OffsetCoord],
    bounds: GridBounds,
    generator: random.Random,
) -> tuple[set[OffsetCoord], set[OffsetCoord]]:
    # 中央 4x4 を核に、隣接陸地数の重み付きで海岸線（フロンティア）を目標面積まで広げる
    land_coords: set[OffsetCoord] = set(core_coords)
    frontier: set[OffsetCoord] = {
        neighbor
        for coord in land_coords
        for neighbor in get_neighbors(coord, bounds)
        if neighbor in growth_box and neighbor not in land_coords
    }
    target_area = generator.randint(NEW_ISLAND_MIN_AREA, NEW_ISLAND_MAX_AREA)
    while len(land_coords) < target_area and frontier:
        candidates = _sort_coords(frontier)
        weights = [_count_land_neighbors(coord, land_coords, bounds) for coord in candidates]
        pick = generator.choices(candidates, weights=weights, k=1)[0]
        frontier.remove(pick)
        land_coords.add(pick)
        for neighbor in get_neighbors(pick, bounds):
            if neighbor in growth_box and neighbor not in land_coords:
                frontier.add(neighbor)
    return land_coords, frontier


def _assign_land_terrains(
    grid: list[list[str]],
    land_coords: set[OffsetCoord],
    bounds: GridBounds,
    generator: random.Random,
) -> None:
    # 内陸ほど平地、縁ほど荒地になりやすいよう隣接陸地数で振り分ける
    plains_probability = NEW_ISLAND_PLAINS_PERMILLE / PROBABILITY_DENOMINATOR
    for coord in _sort_coords(land_coords):
        land_neighbors = _count_land_neighbors(coord, land_coords, bounds)
        if land_neighbors >= NEW_ISLAND_PLAINS_GUARANTEED_NEIGHBORS or (
            land_neighbors >= NEW_ISLAND_PLAINS_CHANCE_NEIGHBORS
            and generator.random() < plains_probability
        ):
            grid[coord.y][coord.x] = TerrainType.PLAINS.value
        else:
            grid[coord.y][coord.x] = TerrainType.WASTELAND.value


def _assign_shallow_terrains(
    grid: list[list[str]],
    frontier: set[OffsetCoord],
    generator: random.Random,
) -> None:
    # 陸地拡張後に残ったフロンティア（海岸線）のみを浅瀬候補にする
    shallow_probability = NEW_ISLAND_SHALLOW_PERMILLE / PROBABILITY_DENOMINATOR
    for coord in _sort_coords(frontier):
        if generator.random() < shallow_probability:
            grid[coord.y][coord.x] = TerrainType.SHALLOW.value


def _place_initial_features(
    grid: list[list[str]],
    core_coords: list[OffsetCoord],
    generator: random.Random,
) -> list[GeneratedMapObject]:
    # 中央 4x4 から森・町・山の配置座標を重複なく選ぶ
    total_spots = NEW_ISLAND_WOODS_COUNT + NEW_ISLAND_TOWN_COUNT + NEW_ISLAND_MOUNTAIN_COUNT
    chosen = generator.sample(core_coords, total_spots)

    woods_coords = chosen[:NEW_ISLAND_WOODS_COUNT]
    town_coords = chosen[NEW_ISLAND_WOODS_COUNT : NEW_ISLAND_WOODS_COUNT + NEW_ISLAND_TOWN_COUNT]
    mountain_coords = chosen[NEW_ISLAND_WOODS_COUNT + NEW_ISLAND_TOWN_COUNT :]

    objects: list[GeneratedMapObject] = []
    for coord in woods_coords:
        grid[coord.y][coord.x] = TerrainType.PLAINS.value
        objects.append(
            GeneratedMapObject(
                coord_x=coord.x,
                coord_y=coord.y,
                layer_id=SURFACE_LAYER_ID,
                object_type=ObjectType.WOODS.value,
                scale=NEW_ISLAND_WOODS_SCALE,
            )
        )

    for coord in town_coords:
        grid[coord.y][coord.x] = TerrainType.PLAINS.value
        objects.append(
            GeneratedMapObject(
                coord_x=coord.x,
                coord_y=coord.y,
                layer_id=SURFACE_LAYER_ID,
                object_type=ObjectType.TOWN.value,
                scale=NEW_ISLAND_TOWN_SCALE,
            )
        )

    for coord in mountain_coords:
        grid[coord.y][coord.x] = TerrainType.MOUNTAIN.value

    return objects


def generate_new_land(
    map_width: int = DEFAULT_MAP_WIDTH,
    map_height: int = DEFAULT_MAP_HEIGHT,
    *,
    is_torus: bool = False,
    rng: random.Random | None = None,
) -> tuple[list[list[str]], list[GeneratedMapObject]]:
    """重み付きフロンティア成長法で新規島の地形グリッド（grid[y][x]）と初期オブジェクトを生成する。"""
    if map_width < NEW_ISLAND_GROWTH_AREA_SIZE or map_height < NEW_ISLAND_GROWTH_AREA_SIZE:
        min_size = NEW_ISLAND_GROWTH_AREA_SIZE
        raise ValueError(
            f"マップサイズは {min_size}x{min_size} 以上である必要があります: "
            f"width={map_width}, height={map_height}"
        )

    generator = rng or random.Random()
    grid: list[list[str]] = [
        [TerrainType.SEA.value for _ in range(map_width)] for _ in range(map_height)
    ]
    bounds = GridBounds(width=map_width, height=map_height, is_torus=is_torus)

    core_coords, growth_box = _build_core_and_growth_areas(map_width, map_height)
    land_coords, frontier = _grow_land_coords(core_coords, growth_box, bounds, generator)
    _assign_land_terrains(grid, land_coords, bounds, generator)
    _assign_shallow_terrains(grid, frontier, generator)
    objects = _place_initial_features(grid, core_coords, generator)

    return grid, objects


def generate_new_island(
    *,
    name: str | None = DEFAULT_ISLAND_NAME,
    rank: int = 1,
    map_width: int = DEFAULT_MAP_WIDTH,
    map_height: int = DEFAULT_MAP_HEIGHT,
    is_torus: bool = False,
    rng: random.Random | None = None,
) -> GeneratedIsland:
    """新規島の地形・初期オブジェクト・初期ステータスをまとめて生成する。"""
    raw_grid, objects = generate_new_land(
        map_width=map_width,
        map_height=map_height,
        is_torus=is_torus,
        rng=rng,
    )
    terrain_grid: list[list[dict[str, object]]] = [
        [{"type": str(cell)} for cell in row] for row in raw_grid
    ]
    area = sum(1 for row in raw_grid for cell in row if cell not in NON_LAND_TERRAINS)
    population = sum(obj.scale or 0 for obj in objects if obj.object_type == ObjectType.TOWN)
    farm = 0
    factory = 0
    mine = 0
    unemployed = max(0, population - (farm + factory + mine))

    return GeneratedIsland(
        map_width=map_width,
        map_height=map_height,
        is_torus=is_torus,
        terrain_grid=terrain_grid,
        objects=objects,
        name=name,
        rank=rank,
        population=population,
        funds=INITIAL_FUNDS,
        food=INITIAL_FOOD,
        area=area,
        farm=farm,
        factory=factory,
        mine=mine,
        unemployed=unemployed,
    )


def create_sector_from_generated_island(
    db: Session,
    *,
    period_id: int,
    sector_id: int,
    island: GeneratedIsland,
    starting_object_id: int | None = None,
) -> ClassicSector:
    """生成済みの新規島から ClassicSector と ClassicMapObject を作成して flush する。"""
    sector = ClassicSector(
        sector_id=sector_id,
        period_id=period_id,
        map_width=island.map_width,
        map_height=island.map_height,
        is_torus=island.is_torus,
        terrain_grid=island.terrain_grid,
        name=island.name,
        rank=island.rank,
        population=island.population,
        funds=island.funds,
        food=island.food,
        area=island.area,
        farm=island.farm,
        factory=island.factory,
        mine=island.mine,
        unemployed=island.unemployed,
    )
    db.add(sector)
    db.flush()

    if starting_object_id is None:
        max_db_object_id = db.scalar(select(func.max(ClassicMapObject.object_id))) or 0
        next_id = max_db_object_id + 1
    else:
        next_id = starting_object_id

    for obj in island.objects:
        db.add(
            ClassicMapObject(
                object_id=next_id,
                sector_id=sector.sector_id,
                layer_id=obj.layer_id,
                coord_x=obj.coord_x,
                coord_y=obj.coord_y,
                object_type=obj.object_type,
                scale=obj.scale,
                level=obj.level,
            )
        )
        next_id += 1
    db.flush()
    return sector
