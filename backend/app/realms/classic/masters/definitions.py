from enum import StrEnum
from typing import TypedDict

from app.realms.classic.config import SURFACE_LAYER_ID


class TerrainType(StrEnum):
    """地形種別。"""

    SEA = "sea"
    SHALLOW = "shallow"
    WASTELAND = "wasteland"
    PLAINS = "plains"
    MOUNTAIN = "mountain"


NON_LAND_TERRAINS: frozenset[TerrainType] = frozenset({TerrainType.SEA, TerrainType.SHALLOW})


class ObjectType(StrEnum):
    """地表オブジェクト種別。"""

    TOWN = "town"
    WOODS = "woods"
    FARM = "farm"
    FACTORY = "factory"
    MINE = "mine"
    OIL_FIELD = "oil_field"


class CommandType(StrEnum):
    """コマンド種別。"""

    NORMAL = "normal"
    FAST = "fast"


class TerrainMasterSeed(TypedDict):
    """地形マスタ初期データ型。"""

    terrain_type: TerrainType | str
    name: str


class LayerMasterSeed(TypedDict):
    """レイヤーマスタ初期データ型。"""

    layer_id: int
    name: str
    category: str
    display_order: int


class CommandMasterSeed(TypedDict):
    """コマンドマスタ初期データ型。"""

    command_code: str
    name: str
    command_type: CommandType
    has_coordinate: bool
    cost: int


TERRAIN_MASTERS: tuple[TerrainMasterSeed, ...] = (
    {"terrain_type": TerrainType.SEA, "name": "海"},
    {"terrain_type": TerrainType.SHALLOW, "name": "浅瀬"},
    {"terrain_type": TerrainType.WASTELAND, "name": "荒地"},
    {"terrain_type": TerrainType.PLAINS, "name": "平地"},
    {"terrain_type": TerrainType.MOUNTAIN, "name": "山"},
)

LAYER_MASTERS: tuple[LayerMasterSeed, ...] = (
    {
        "layer_id": SURFACE_LAYER_ID,
        "name": "地表",
        "category": "surface",
        "display_order": SURFACE_LAYER_ID,
    },
)

COMMAND_MASTERS: tuple[CommandMasterSeed, ...] = (
    {
        "command_code": "LEVELING",
        "name": "整地",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 5,
    },
    {
        "command_code": "LEVELING_FAST",
        "name": "地ならし",
        "command_type": CommandType.FAST,
        "has_coordinate": True,
        "cost": 100,
    },
    {
        "command_code": "RECLAIM",
        "name": "埋め立て",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 150,
    },
    {
        "command_code": "EXCAVATION",
        "name": "掘削",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 200,
    },
    {
        "command_code": "FOREST",
        "name": "植林",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 50,
    },
    {
        "command_code": "FARM",
        "name": "農場整備",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 20,
    },
    {
        "command_code": "FACTORY",
        "name": "工場建設",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 100,
    },
    {
        "command_code": "MINE",
        "name": "採掘場整備",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 300,
    },
    {
        "command_code": "MISSILE_NORMAL",
        "name": "通常ミサイル",
        "command_type": CommandType.NORMAL,
        "has_coordinate": True,
        "cost": 20,
    },
    {
        "command_code": "RECRUIT",
        "name": "誘致活動",
        "command_type": CommandType.NORMAL,
        "has_coordinate": False,
        "cost": 1000,
    },
    {
        "command_code": "EXPORT_FOOD",
        "name": "食料輸出",
        "command_type": CommandType.FAST,
        "has_coordinate": False,
        "cost": 0,
    },
)
