from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.realms.classic.masters.definitions import (
    COMMAND_MASTERS,
    LAYER_MASTERS,
    TERRAIN_MASTERS,
)
from app.realms.classic.masters.models import (
    ClassicCommandMaster,
    ClassicLayerMaster,
    ClassicTerrainMaster,
)
from app.realms.classic.objects.models import ClassicMapObject
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.sectors.models import ClassicSector
from app.realms.classic.seed import seed_classic


def test_seed_classic_is_idempotent(db: Session) -> None:
    """seed_classic を2回実行しても各テーブルの件数が変わらないことを確認する。"""
    seed_classic(db)
    seed_classic(db)

    terrain_count = db.scalar(select(func.count()).select_from(ClassicTerrainMaster))
    layer_count = db.scalar(select(func.count()).select_from(ClassicLayerMaster))
    command_count = db.scalar(select(func.count()).select_from(ClassicCommandMaster))
    period_count = db.scalar(select(func.count()).select_from(ClassicPeriod))
    sector_count = db.scalar(select(func.count()).select_from(ClassicSector))
    object_count = db.scalar(select(func.count()).select_from(ClassicMapObject))

    assert terrain_count == len(TERRAIN_MASTERS)
    assert layer_count == len(LAYER_MASTERS)
    assert command_count == len(COMMAND_MASTERS)
    assert period_count == 1
    assert sector_count == 1
    assert object_count == 7


def test_seed_classic_updates_master_names(db: Session) -> None:
    """マスタ名・コスト変更後に seed_classic を再実行すると元へ戻ることを確認する。"""
    seed_classic(db)

    terrain = db.get(ClassicTerrainMaster, "sea")
    command = db.get(ClassicCommandMaster, "LEVELING")
    assert terrain is not None
    assert command is not None

    original_terrain_name = terrain.name
    original_command_name = command.name
    original_command_cost = command.cost
    terrain.name = "変更後の海"
    command.name = "変更後の整地"
    command.cost = 999
    db.commit()

    seed_classic(db)

    refreshed_terrain = db.get(ClassicTerrainMaster, "sea")
    refreshed_command = db.get(ClassicCommandMaster, "LEVELING")
    assert refreshed_terrain is not None
    assert refreshed_command is not None
    assert refreshed_terrain.name == original_terrain_name
    assert refreshed_command.name == original_command_name
    assert refreshed_command.cost == original_command_cost


def test_seed_classic_objects_match_sector_status_and_terrain(db: Session) -> None:
    """シード投入されたオブジェクトの集計値・配置地形がセクターステータスと整合することを確認する。"""
    seed_classic(db)

    sector = db.get(ClassicSector, 1)
    assert sector is not None
    objects = db.scalars(
        select(ClassicMapObject).where(ClassicMapObject.sector_id == sector.sector_id)
    ).all()

    land_count = sum(
        1
        for row in sector.terrain_grid
        for cell in row
        if cell.get("type") not in ("sea", "shallow")
    )
    population = sum(obj.scale or 0 for obj in objects if obj.object_type == "town")
    farm = sum(obj.scale or 0 for obj in objects if obj.object_type == "farm")
    factory = sum(obj.scale or 0 for obj in objects if obj.object_type == "factory")
    mine = sum(obj.scale or 0 for obj in objects if obj.object_type == "mine")

    assert sector.area == land_count == 24
    assert sector.population == population == 18500
    assert sector.farm == farm == 10000
    assert sector.factory == factory == 0
    assert sector.mine == mine == 5000
    assert sector.unemployed == max(0, population - (farm + factory + mine)) == 3500

    for obj in objects:
        terrain_type = sector.terrain_grid[obj.coord_y][obj.coord_x].get("type")
        if obj.object_type in ("town", "farm", "woods"):
            assert terrain_type == "plains"
        elif obj.object_type == "mine":
            assert terrain_type == "mountain"
