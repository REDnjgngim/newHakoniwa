from collections.abc import Sequence

from app.realms.classic.config import EXCESS_FOOD_FUNDS_DIVISOR, MAX_FOOD, MAX_FUNDS
from app.realms.classic.engine.state import ClassicWorldState


def execute_turn_settlement(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """食料超過分換金・資金上限切り捨て・最終ステータス再集計を行う。"""
    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        if sector.food > MAX_FOOD:
            excess_food = sector.food - MAX_FOOD
            sector.funds += excess_food // EXCESS_FOOD_FUNDS_DIVISOR
            sector.food = MAX_FOOD

        sector.funds = min(MAX_FUNDS, sector.funds)
        sector.recalculate_stats()
