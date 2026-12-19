import random
from collections import deque

import pytest

from app.core.hex import GridBounds, OffsetCoord, get_neighbors
from app.realms.classic.config import (
    INITIAL_FOOD,
    INITIAL_FUNDS,
    NEW_ISLAND_MAX_AREA,
    NEW_ISLAND_MIN_AREA,
    SURFACE_LAYER_ID,
)
from app.realms.classic.masters.definitions import (
    NON_LAND_TERRAINS,
    ObjectType,
    TerrainType,
)
from app.realms.classic.sectors.island_generator import (
    generate_new_island,
    generate_new_land,
)


def test_generate_new_island_structure_and_stats_consistency() -> None:
    """生成された島の地形・オブジェクト配置・集計ステータスが整合している。"""
    island = generate_new_island(name="テスト島", rank=1, rng=random.Random(12345))

    assert island.name == "テスト島"
    assert island.rank == 1
    assert island.is_torus is False
    assert island.funds == INITIAL_FUNDS
    assert island.food == INITIAL_FOOD
    assert len(island.terrain_grid) == island.map_height
    assert all(len(row) == island.map_width for row in island.terrain_grid)

    coords = [(obj.coord_x, obj.coord_y) for obj in island.objects]
    assert len(set(coords)) == len(island.objects)

    for obj in island.objects:
        assert obj.layer_id == SURFACE_LAYER_ID
        assert 4 <= obj.coord_x <= 7
        assert 4 <= obj.coord_y <= 7
        if obj.object_type in (ObjectType.WOODS, ObjectType.TOWN):
            assert island.terrain_grid[obj.coord_y][obj.coord_x]["type"] == TerrainType.PLAINS

    land_count = sum(
        1
        for row in island.terrain_grid
        for cell in row
        if cell.get("type") not in NON_LAND_TERRAINS
    )
    assert island.area == land_count

    expected_population = sum(
        obj.scale or 0 for obj in island.objects if obj.object_type == ObjectType.TOWN
    )
    assert island.population == expected_population
    assert island.unemployed == max(
        0, island.population - (island.farm + island.factory + island.mine)
    )


def test_generate_new_island_keeps_outer_two_rings_as_sea() -> None:
    """複数シードで生成しても外周 2 マスがすべて海のままである。"""
    for seed in range(20):
        island = generate_new_island(rng=random.Random(seed))
        for y, row in enumerate(island.terrain_grid):
            for x, cell in enumerate(row):
                if x < 2 or x >= 10 or y < 2 or y >= 10:
                    assert cell["type"] == TerrainType.SEA


def test_generate_new_island_is_deterministic_with_seed_and_varies_across_seeds() -> None:
    """同一シードで完全一致し、異なるシードでは地形または配置が変化する。"""
    island_a = generate_new_island(rng=random.Random(777))
    island_b = generate_new_island(rng=random.Random(777))
    island_c = generate_new_island(rng=random.Random(778))

    assert island_a == island_b
    assert island_a != island_c


def test_generate_new_land_rejects_too_small_map() -> None:
    """8×8 未満のマップサイズでは ValueError を送出する。"""
    with pytest.raises(ValueError):
        generate_new_land(map_width=7, map_height=12)

    with pytest.raises(ValueError):
        generate_new_land(map_width=12, map_height=7)


def test_generate_new_island_area_stays_within_target_range() -> None:
    """複数シードで生成した島の面積が目標範囲（26〜35）に必ず収まる。"""
    for seed in range(30):
        island = generate_new_island(rng=random.Random(seed))
        assert NEW_ISLAND_MIN_AREA <= island.area <= NEW_ISLAND_MAX_AREA


def test_generate_new_island_land_is_single_connected_component() -> None:
    """複数シードで生成した陸地がすべて単一連結になり離れ小島が発生しない。"""
    bounds = GridBounds(width=12, height=12, is_torus=False)
    for seed in range(30):
        island = generate_new_island(rng=random.Random(seed))
        land_coords = {
            OffsetCoord(x=x, y=y)
            for y, row in enumerate(island.terrain_grid)
            for x, cell in enumerate(row)
            if cell.get("type") not in NON_LAND_TERRAINS
        }
        start = next(iter(land_coords))
        visited = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in get_neighbors(current, bounds):
                if neighbor in land_coords and neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        assert visited == land_coords


def test_generate_new_island_shallow_tiles_are_adjacent_to_land() -> None:
    """すべての浅瀬マスが少なくとも 1 つの陸地マスに隣接している。"""
    bounds = GridBounds(width=12, height=12, is_torus=False)
    for seed in range(30):
        island = generate_new_island(rng=random.Random(seed))
        land_coords = {
            OffsetCoord(x=x, y=y)
            for y, row in enumerate(island.terrain_grid)
            for x, cell in enumerate(row)
            if cell.get("type") not in NON_LAND_TERRAINS
        }
        shallow_coords = [
            OffsetCoord(x=x, y=y)
            for y, row in enumerate(island.terrain_grid)
            for x, cell in enumerate(row)
            if cell.get("type") == TerrainType.SHALLOW
        ]
        for shallow in shallow_coords:
            assert any(neighbor in land_coords for neighbor in get_neighbors(shallow, bounds))
