from collections.abc import Sequence
from uuid import uuid4

from app.core.hex import OffsetCoord, get_neighbors
from app.realms.classic.config import (
    NATURAL_TOWN_SPAWN_PERMILLE,
    OIL_FIELD_DEPLETION_PERMILLE,
    PROBABILITY_DENOMINATOR,
    SURFACE_LAYER_ID,
    TOWN_CITY_THRESHOLD,
    TOWN_INITIAL_SCALE,
    TOWN_MAX_SCALE,
    WOODS_GROWTH_STEP,
    WOODS_MAX_SCALE,
)
from app.realms.classic.engine.state import ClassicWorldState, MapObjectState


def execute_tile_growth(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """単ヘックス成長処理（都市成長・自然村発生・森成長・海底油田収入/枯渇）。"""
    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        is_food_shortage = sector.food == 0
        is_attracted = sector.attraction_active_this_turn
        bounds = sector.grid_bounds()

        # 同一ターン内での自然村連鎖発生を防ぐため、開始時点の村・町・都市・農場座標を固定する
        initial_settlement_coords: set[OffsetCoord] = {
            OffsetCoord(x=obj.coord_x, y=obj.coord_y)
            for obj in sector.objects_by_coord.values()
            if obj.object_type in ("town", "farm")
        }

        coords = [
            OffsetCoord(x=x, y=y) for y in range(sector.map_height) for x in range(sector.map_width)
        ]
        world.rng.shuffle(coords)

        for coord in coords:
            obj = sector.get_object(coord)
            if obj is not None:
                if obj.object_type == "town":
                    scale = obj.scale or 0
                    if is_food_shortage:
                        delta = world.rng.randint(-30, -1) * 100
                    elif scale < TOWN_CITY_THRESHOLD:
                        delta = (
                            world.rng.randint(10, 30) * 100
                            if is_attracted
                            else world.rng.randint(1, 10) * 100
                        )
                    else:
                        delta = world.rng.randint(1, 3) * 100 if is_attracted else 0

                    new_scale = max(0, min(TOWN_MAX_SCALE, scale + delta))
                    if new_scale == 0:
                        sector.remove_object(coord)
                    else:
                        obj.scale = new_scale
                elif obj.object_type == "woods":
                    obj.scale = min(WOODS_MAX_SCALE, (obj.scale or 0) + WOODS_GROWTH_STEP)
                elif obj.object_type == "oil_field":
                    sector.funds += 1000
                    if (
                        world.rng.randint(1, PROBABILITY_DENOMINATOR)
                        <= OIL_FIELD_DEPLETION_PERMILLE
                    ):
                        sector.remove_object(coord)
                continue

            if sector.get_terrain(coord).type == "plains":
                neighbors = get_neighbors(coord, bounds)
                if (
                    any(neighbor in initial_settlement_coords for neighbor in neighbors)
                    and world.rng.randint(1, PROBABILITY_DENOMINATOR) <= NATURAL_TOWN_SPAWN_PERMILLE
                ):
                    sector.set_object(
                        MapObjectState(
                            object_id=str(uuid4()),
                            layer_id=SURFACE_LAYER_ID,
                            coord_x=coord.x,
                            coord_y=coord.y,
                            object_type="town",
                            scale=TOWN_INITIAL_SCALE,
                            level=None,
                        )
                    )
