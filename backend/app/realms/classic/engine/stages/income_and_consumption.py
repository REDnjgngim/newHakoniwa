from collections.abc import Sequence

from app.realms.classic.config import (
    FARM_FOOD_PRODUCTION_UNIT,
    FOOD_CONSUMPTION_PERCENT,
    WORKPLACE_FUNDS_DIVISOR,
)
from app.realms.classic.engine.state import ClassicWorldState


def execute_income_and_consumption(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """最新規模に基づく食料生産・資金収入・食料消費を行う"""
    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        effective_farm = min(sector.population, sector.farm)
        sector.food += (effective_farm // FARM_FOOD_PRODUCTION_UNIT) * FARM_FOOD_PRODUCTION_UNIT

        remaining_population = max(0, sector.population - sector.farm)
        workplace_capacity = sector.factory + sector.mine
        workers = min(remaining_population, workplace_capacity)
        sector.funds += workers // WORKPLACE_FUNDS_DIVISOR

        food_consumption = (sector.population * FOOD_CONSUMPTION_PERCENT) // 100
        sector.food = max(0, sector.food - food_consumption)
