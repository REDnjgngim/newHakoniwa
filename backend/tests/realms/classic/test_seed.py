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

    assert terrain_count == len(TERRAIN_MASTERS)
    assert layer_count == len(LAYER_MASTERS)
    assert command_count == len(COMMAND_MASTERS)
    assert period_count == 1
    assert sector_count == 1


def test_seed_classic_updates_master_names(db: Session) -> None:
    """マスタの名前が変更されていた場合に seed_classic の再実行で更新されることを確認する。"""
    seed_classic(db)

    terrain = db.get(ClassicTerrainMaster, "sea")
    command = db.get(ClassicCommandMaster, "LEVELING")
    assert terrain is not None
    assert command is not None

    original_terrain_name = terrain.name
    original_command_name = command.name
    terrain.name = "変更後の海"
    command.name = "変更後の整地"
    db.commit()

    seed_classic(db)

    refreshed_terrain = db.get(ClassicTerrainMaster, "sea")
    refreshed_command = db.get(ClassicCommandMaster, "LEVELING")
    assert refreshed_terrain is not None
    assert refreshed_command is not None
    assert refreshed_terrain.name == original_terrain_name
    assert refreshed_command.name == original_command_name
