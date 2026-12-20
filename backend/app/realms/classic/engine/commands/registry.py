from types import MappingProxyType

from app.realms.classic.config import (
    FACTORY_INITIAL_SCALE,
    FACTORY_MAX_SCALE,
    FACTORY_UPGRADE_STEP,
    FARM_INITIAL_SCALE,
    FARM_MAX_SCALE,
    FARM_UPGRADE_STEP,
    MINE_INITIAL_SCALE,
    MINE_MAX_SCALE,
    MINE_UPGRADE_STEP,
    WOODS_INITIAL_SCALE,
)
from app.realms.classic.engine.commands.effects import (
    buried_treasure_effect,
    execute_leveling,
    execute_reclaim,
    make_facility_check,
    make_facility_executor,
    shallow_law_effect,
)
from app.realms.classic.engine.commands.spec import CommandSpec
from app.realms.classic.engine.commands.special import (
    check_excavation_params,
    check_export_food_params,
    check_export_food_stock,
    execute_excavation,
    execute_export_food,
    execute_recruit,
    resolve_excavation_cost,
)
from app.realms.classic.masters.definitions import ObjectType, TerrainType

_LEVELING_ALLOWED_OBJECTS = frozenset(
    {
        ObjectType.TOWN,
        ObjectType.WOODS,
        ObjectType.FARM,
        ObjectType.FACTORY,
    }
)

_EXCAVATION_ALLOWED_OBJECTS = frozenset(
    {
        ObjectType.TOWN,
        ObjectType.WOODS,
        ObjectType.FARM,
        ObjectType.FACTORY,
        ObjectType.MINE,
    }
)

_SPECS: tuple[CommandSpec, ...] = (
    CommandSpec(
        command_code="LEVELING",
        allowed_terrains=frozenset({TerrainType.WASTELAND, TerrainType.PLAINS}),
        allowed_objects=_LEVELING_ALLOWED_OBJECTS,
        execute=execute_leveling,
        side_effects=(buried_treasure_effect,),
    ),
    CommandSpec(
        command_code="LEVELING_FAST",
        allowed_terrains=frozenset({TerrainType.WASTELAND, TerrainType.PLAINS}),
        allowed_objects=_LEVELING_ALLOWED_OBJECTS,
        execute=execute_leveling,
    ),
    CommandSpec(
        command_code="RECLAIM",
        allowed_terrains=frozenset({TerrainType.SEA, TerrainType.SHALLOW}),
        allowed_objects=frozenset({ObjectType.OIL_FIELD}),
        execute=execute_reclaim,
        side_effects=(shallow_law_effect,),
    ),
    CommandSpec(
        command_code="EXCAVATION",
        allowed_terrains=frozenset(
            {
                TerrainType.MOUNTAIN,
                TerrainType.WASTELAND,
                TerrainType.PLAINS,
                TerrainType.SHALLOW,
                TerrainType.SEA,
            }
        ),
        allowed_objects=_EXCAVATION_ALLOWED_OBJECTS,
        param_check=check_excavation_params,
        cost_resolver=resolve_excavation_cost,
        execute=execute_excavation,
    ),
    CommandSpec(
        command_code="FOREST",
        allowed_terrains=frozenset({TerrainType.PLAINS}),
        allowed_objects=frozenset({ObjectType.TOWN}),
        execute=make_facility_executor(
            object_type=ObjectType.WOODS,
            initial_scale=WOODS_INITIAL_SCALE,
            upgrade_step=0,
            max_scale=WOODS_INITIAL_SCALE,
        ),
    ),
    CommandSpec(
        command_code="FARM",
        allowed_terrains=frozenset({TerrainType.PLAINS}),
        allowed_objects=frozenset({ObjectType.TOWN, ObjectType.FARM}),
        custom_check=make_facility_check(ObjectType.FARM, FARM_MAX_SCALE),
        execute=make_facility_executor(
            object_type=ObjectType.FARM,
            initial_scale=FARM_INITIAL_SCALE,
            upgrade_step=FARM_UPGRADE_STEP,
            max_scale=FARM_MAX_SCALE,
        ),
    ),
    CommandSpec(
        command_code="FACTORY",
        allowed_terrains=frozenset({TerrainType.PLAINS}),
        allowed_objects=frozenset({ObjectType.TOWN, ObjectType.FACTORY}),
        custom_check=make_facility_check(ObjectType.FACTORY, FACTORY_MAX_SCALE),
        execute=make_facility_executor(
            object_type=ObjectType.FACTORY,
            initial_scale=FACTORY_INITIAL_SCALE,
            upgrade_step=FACTORY_UPGRADE_STEP,
            max_scale=FACTORY_MAX_SCALE,
        ),
    ),
    CommandSpec(
        command_code="MINE",
        allowed_terrains=frozenset({TerrainType.MOUNTAIN}),
        allowed_objects=frozenset({ObjectType.MINE}),
        custom_check=make_facility_check(ObjectType.MINE, MINE_MAX_SCALE),
        execute=make_facility_executor(
            object_type=ObjectType.MINE,
            initial_scale=MINE_INITIAL_SCALE,
            upgrade_step=MINE_UPGRADE_STEP,
            max_scale=MINE_MAX_SCALE,
        ),
    ),
    CommandSpec(
        command_code="MISSILE_NORMAL",
        is_supported=False,
    ),
    CommandSpec(
        command_code="RECRUIT",
        requires_coordinate=False,
        execute=execute_recruit,
    ),
    CommandSpec(
        command_code="EXPORT_FOOD",
        requires_coordinate=False,
        is_stackable=False,
        param_check=check_export_food_params,
        custom_check=check_export_food_stock,
        execute=execute_export_food,
    ),
)

COMMAND_SPECS: MappingProxyType[str, CommandSpec] = MappingProxyType(
    {spec.command_code: spec for spec in _SPECS}
)


def get_command_spec(command_code: str) -> CommandSpec | None:
    """コマンドコードに対応する CommandSpec を返す。"""
    return COMMAND_SPECS.get(command_code)
