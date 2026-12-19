from collections.abc import Sequence

from app.core.events import EventVisibility
from app.realms.classic.config import (
    FARM_FOOD_PRODUCTION_UNIT,
    FOOD_CONSUMPTION_PERCENT,
    WORKPLACE_FUNDS_DIVISOR,
)
from app.realms.classic.engine.state import ClassicWorldState
from app.realms.classic.logs.events import ResourceChangeCause, ResourceType
from app.realms.classic.logs.formatter import emit_resource_change


def execute_income_and_consumption(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """最新規模に基づく食料生産・資金収入・食料消費を行う"""
    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        effective_farm = min(sector.population, sector.farm)
        food_produced = (effective_farm // FARM_FOOD_PRODUCTION_UNIT) * FARM_FOOD_PRODUCTION_UNIT
        sector.food += food_produced
        if food_produced > 0:
            emit_resource_change(
                world.events,
                sector_id=sector.sector_id,
                sector_name=sector.name,
                resource_type=ResourceType.FOOD,
                delta=food_produced,
                after_value=sector.food,
                cause=ResourceChangeCause.FOOD_PRODUCTION,
                visibility=EventVisibility.SECRET,
            )

        remaining_population = max(0, sector.population - sector.farm)
        workplace_capacity = sector.factory + sector.mine
        workers = min(remaining_population, workplace_capacity)
        funds_income = workers // WORKPLACE_FUNDS_DIVISOR
        sector.funds += funds_income
        if funds_income > 0:
            emit_resource_change(
                world.events,
                sector_id=sector.sector_id,
                sector_name=sector.name,
                resource_type=ResourceType.FUNDS,
                delta=funds_income,
                after_value=sector.funds,
                cause=ResourceChangeCause.FUNDS_INCOME,
                visibility=EventVisibility.SECRET,
            )

        before_food = sector.food
        food_consumption = (sector.population * FOOD_CONSUMPTION_PERCENT) // 100
        sector.food = max(0, sector.food - food_consumption)
        actual_consumed = before_food - sector.food
        if actual_consumed > 0:
            extra_metadata: dict[str, object] | None = (
                {"planned_consumption": food_consumption}
                if actual_consumed != food_consumption
                else None
            )
            emit_resource_change(
                world.events,
                sector_id=sector.sector_id,
                sector_name=sector.name,
                resource_type=ResourceType.FOOD,
                delta=-actual_consumed,
                after_value=sector.food,
                cause=ResourceChangeCause.FOOD_CONSUMPTION,
                visibility=EventVisibility.SECRET,
                extra_metadata=extra_metadata,
            )
