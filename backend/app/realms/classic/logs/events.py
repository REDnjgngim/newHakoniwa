"""クラシック箱庭固有のイベントカテゴリおよび補助 Enum 定義。"""

from enum import StrEnum


class ClassicEventType(StrEnum):
    """クラシック箱庭のイベントカテゴリ。"""

    COMMAND_EXECUTE = "command_execute"
    COMMAND_SKIPPED = "command_skipped"
    TERRAIN_CHANGE = "terrain_change"
    OBJECT_CHANGE = "object_change"
    RESOURCE_CHANGE = "resource_change"


class TerrainChangeCause(StrEnum):
    """地形変化イベントの要因コード。"""

    COMMAND = "command"
    SHALLOW_RULE = "shallow_rule"


class ObjectChangeAction(StrEnum):
    """オブジェクト変化イベントの操作区分。"""

    CREATED = "created"
    UPDATED = "updated"
    REMOVED = "removed"


class ObjectChangeCause(StrEnum):
    """オブジェクト変化イベントの要因コード。"""

    COMMAND = "command"
    SHALLOW_RULE = "shallow_rule"
    EXCAVATION = "excavation"
    DEPLETION = "depletion"
    NATURAL_SPAWN = "natural_spawn"
    NATURAL_GROWTH = "natural_growth"
    ATTRACTED_GROWTH = "attracted_growth"
    FOOD_SHORTAGE = "food_shortage"


class ResourceType(StrEnum):
    """資源変動イベントの対象資源。"""

    FUNDS = "funds"
    FOOD = "food"


class ResourceChangeCause(StrEnum):
    """資源変動イベントの要因コード。"""

    BURIED_TREASURE = "buried_treasure"
    EXPORT_FOOD = "export_food"
    OIL_FIELD_INCOME = "oil_field_income"
    EXCESS_FOOD_CONVERSION = "excess_food_conversion"
    FUNDS_CAP = "funds_cap"
    FOOD_PRODUCTION = "food_production"
    FUNDS_INCOME = "funds_income"
    FOOD_CONSUMPTION = "food_consumption"
