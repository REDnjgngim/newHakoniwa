"""クラシック箱庭固有のイベント種別および補助 Enum 定義。"""

from enum import StrEnum


class ClassicEventType(StrEnum):
    """クラシック箱庭のイベント種別。"""

    COMMAND_EXECUTED = "command_executed"
    COMMAND_SKIPPED = "command_skipped"
    BURIED_TREASURE = "buried_treasure"
    TERRAIN_CHANGE = "terrain_change"
    OIL_FIELD_DISCOVERED = "oil_field_discovered"
    OIL_FIELD_DEPLETED = "oil_field_depleted"
    TOWN_SPAWNED = "town_spawned"
    TOWN_VANISHED = "town_vanished"
    POPULATION_CHANGE = "population_change"
    WOODS_GROWTH = "woods_growth"
    RESOURCE_CHANGE = "resource_change"


class ResourceType(StrEnum):
    """資源変動イベントの対象資源。"""

    FUNDS = "funds"
    FOOD = "food"


class ResourceChangeCause(StrEnum):
    """資源変動イベントの要因コード。"""

    OIL_FIELD_INCOME = "oil_field_income"
    EXCESS_FOOD_CONVERSION = "excess_food_conversion"
    FUNDS_CAP = "funds_cap"
    FOOD_PRODUCTION = "food_production"
    FUNDS_INCOME = "funds_income"
    FOOD_CONSUMPTION = "food_consumption"


class PopulationChangeCause(StrEnum):
    """人口変動・消滅イベントの要因コード。"""

    NATURAL_GROWTH = "natural_growth"
    ATTRACTED_GROWTH = "attracted_growth"
    FOOD_SHORTAGE = "food_shortage"


class TerrainChangeCause(StrEnum):
    """副次的な地形変化イベントの要因コード。"""

    SHALLOW_RULE = "shallow_rule"
