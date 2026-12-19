from collections.abc import Sequence

from app.realms.classic.config import EXCESS_FOOD_FUNDS_DIVISOR, MAX_FOOD, MAX_FUNDS
from app.realms.classic.engine.state import ClassicWorldState
from app.realms.classic.logs.events import ResourceChangeCause, ResourceType
from app.realms.classic.logs.formatter import emit_resource_change


def execute_turn_settlement(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """食料超過分換金・資金上限切り捨て・最終ステータス再集計を行う。"""
    for sector_id in sector_ids:
        sector = world.sectors[sector_id]
        if sector.food > MAX_FOOD:
            excess_food = sector.food - MAX_FOOD
            funds_gained = excess_food // EXCESS_FOOD_FUNDS_DIVISOR
            sector.funds += funds_gained
            sector.food = MAX_FOOD
            with world.events.action_scope():
                emit_resource_change(
                    world.events,
                    sector_id=sector.sector_id,
                    sector_name=sector.name,
                    resource_type=ResourceType.FOOD,
                    delta=-excess_food,
                    after_value=sector.food,
                    cause=ResourceChangeCause.EXCESS_FOOD_CONVERSION,
                )
                if funds_gained > 0:
                    emit_resource_change(
                        world.events,
                        sector_id=sector.sector_id,
                        sector_name=sector.name,
                        resource_type=ResourceType.FUNDS,
                        delta=funds_gained,
                        after_value=sector.funds,
                        cause=ResourceChangeCause.EXCESS_FOOD_CONVERSION,
                        extra_metadata={"excess_food": excess_food},
                    )

        before_funds = sector.funds
        sector.funds = min(MAX_FUNDS, sector.funds)
        if before_funds > MAX_FUNDS:
            emit_resource_change(
                world.events,
                sector_id=sector.sector_id,
                sector_name=sector.name,
                resource_type=ResourceType.FUNDS,
                delta=-(before_funds - MAX_FUNDS),
                after_value=sector.funds,
                cause=ResourceChangeCause.FUNDS_CAP,
            )
        sector.recalculate_stats()
