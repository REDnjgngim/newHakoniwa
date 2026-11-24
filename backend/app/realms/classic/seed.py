import json
from datetime import datetime
from pathlib import Path
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db.session import get_session_factory
from app.realms.classic.masters import (
    COMMAND_MASTERS,
    LAYER_MASTERS,
    TERRAIN_MASTERS,
)
from app.realms.classic.models import (
    ClassicCommandMaster,
    ClassicLayerMaster,
    ClassicPeriod,
    ClassicSector,
    ClassicTerrainMaster,
)

DEV_SECTOR_JSON_PATH = Path(__file__).resolve().parent / "seed_data" / "dev_sector.json"


class _PeriodSeedData(TypedDict):
    realmId: int
    periodNo: int
    globalTurn: int
    nextTurnAt: str


class _SectorStatusSeedData(TypedDict):
    name: str
    rank: int
    population: int
    funds: int
    food: int
    area: int
    farm: int
    factory: int
    mine: int
    unemployed: int


class _SectorSeedData(TypedDict):
    sectorId: int
    mapWidth: int
    mapHeight: int
    isTorus: bool
    status: _SectorStatusSeedData
    terrainGrid: list[list[dict[str, object]]]


class _DevSeedPayload(TypedDict):
    period: _PeriodSeedData
    sector: _SectorSeedData


def _upsert_masters(db: Session) -> None:
    """地形・レイヤー・コマンドマスタを冪等に投入・更新する。"""
    for terrain in TERRAIN_MASTERS:
        existing_terrain = db.get(ClassicTerrainMaster, terrain["terrain_type"])
        if existing_terrain is None:
            db.add(
                ClassicTerrainMaster(
                    terrain_type=terrain["terrain_type"],
                    name=terrain["name"],
                )
            )
        else:
            existing_terrain.name = terrain["name"]

    for layer in LAYER_MASTERS:
        existing_layer = db.get(ClassicLayerMaster, layer["layer_id"])
        if existing_layer is None:
            db.add(
                ClassicLayerMaster(
                    layer_id=layer["layer_id"],
                    name=layer["name"],
                    category=layer["category"],
                    display_order=layer["display_order"],
                )
            )
        else:
            existing_layer.name = layer["name"]
            existing_layer.category = layer["category"]
            existing_layer.display_order = layer["display_order"]

    for command in COMMAND_MASTERS:
        existing_command = db.get(ClassicCommandMaster, command["command_code"])
        if existing_command is None:
            db.add(
                ClassicCommandMaster(
                    command_code=command["command_code"],
                    name=command["name"],
                    command_type=command["command_type"],
                    has_coordinate=command["has_coordinate"],
                )
            )
        else:
            existing_command.name = command["name"]
            existing_command.command_type = command["command_type"]
            existing_command.has_coordinate = command["has_coordinate"]


def seed_classic(db: Session, seed_path: Path = DEV_SECTOR_JSON_PATH) -> None:
    """クラシック箱庭のマスタと開発用初期データを冪等にシードする。"""
    _upsert_masters(db)
    print(
        f"マスタを同期しました（地形:{len(TERRAIN_MASTERS)}件, "
        f"レイヤー:{len(LAYER_MASTERS)}件, コマンド:{len(COMMAND_MASTERS)}件）。"
    )

    raw_payload: _DevSeedPayload = json.loads(seed_path.read_text(encoding="utf-8"))
    period_data = raw_payload["period"]
    sector_data = raw_payload["sector"]

    period = db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == period_data["realmId"],
            ClassicPeriod.period_no == period_data["periodNo"],
        )
    )
    if period is None:
        period = ClassicPeriod(
            realm_id=period_data["realmId"],
            period_no=period_data["periodNo"],
            global_turn=period_data["globalTurn"],
            next_turn_at=datetime.fromisoformat(period_data["nextTurnAt"]),
        )
        db.add(period)
        db.flush()
        print(
            f"開催データを作成しました"
            f"（realm_id={period.realm_id}, period_no={period.period_no}）。"
        )
    else:
        print(
            f"開催データは既に存在するためスキップしました"
            f"（realm_id={period.realm_id}, period_no={period.period_no}）。"
        )

    existing_sector = db.get(ClassicSector, sector_data["sectorId"])
    if existing_sector is None:
        status = sector_data["status"]
        sector = ClassicSector(
            sector_id=sector_data["sectorId"],
            period_id=period.period_id,
            map_width=sector_data["mapWidth"],
            map_height=sector_data["mapHeight"],
            is_torus=sector_data["isTorus"],
            terrain_grid=sector_data["terrainGrid"],
            name=status["name"],
            rank=status["rank"],
            population=status["population"],
            funds=status["funds"],
            food=status["food"],
            area=status["area"],
            farm=status["farm"],
            factory=status["factory"],
            mine=status["mine"],
            unemployed=status["unemployed"],
        )
        db.add(sector)
        print(f"開発用セクターを作成しました（sector_id={sector.sector_id}, name={sector.name}）。")
    else:
        print(
            f"開発用セクターは既に存在するためスキップしました"
            f"（sector_id={existing_sector.sector_id}, name={existing_sector.name}）。"
        )

    db.commit()
    print("クラシック箱庭のシード処理が完了しました。")


if __name__ == "__main__":
    session_factory = get_session_factory()
    with session_factory() as session:
        seed_classic(session)
