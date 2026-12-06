from collections.abc import Sequence

from app.realms.classic.engine.state import ClassicWorldState


def execute_income_and_consumption(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """最新規模に基づく食料生産・資金収入・食料消費を行う"""
    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        effective_farm = min(sector.population, sector.farm)
        sector.food += (effective_farm // 100) * 100

        remaining_population = max(0, sector.population - sector.farm)
        workplace_capacity = sector.factory + sector.mine
        workers = min(remaining_population, workplace_capacity)
        sector.funds += workers // 1000

        food_consumption = (sector.population * 20) // 100
        sector.food = max(0, sector.food - food_consumption)
