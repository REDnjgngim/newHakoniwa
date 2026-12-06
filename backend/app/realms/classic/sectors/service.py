from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.masters.cache import get_masters_snapshot
from app.realms.classic.masters.schemas import LayerMasterSchema
from app.realms.classic.objects.queries import list_sector_map_objects
from app.realms.classic.objects.schemas import MapObjectSchema
from app.realms.classic.reservations.service import list_reservation_commands
from app.realms.classic.sectors import terrain_store
from app.realms.classic.sectors.models import ClassicSector
from app.realms.classic.sectors.schemas import (
    SectorMapResponse,
    SectorOverviewResponse,
    SectorStatusSchema,
    TerrainCellSchema,
)


def get_sector_overview(db: Session, sector: ClassicSector) -> SectorOverviewResponse:
    """セクターのステータスと予約コマンド一覧を取得する。"""
    commands = list_reservation_commands(db, sector.sector_id)

    return SectorOverviewResponse(
        sector_id=sector.sector_id,
        status=SectorStatusSchema.model_validate(sector),
        commands=commands,
    )


def get_sector_map(db: Session, sector: ClassicSector) -> SectorMapResponse:
    """セクターのマップ本体を取得する。"""
    raw_terrain = terrain_store.load_terrain(db, sector.sector_id)
    if raw_terrain is None:
        raise NotFoundError("指定されたセクターの地形データが見つかりません")

    terrain_grid = [[TerrainCellSchema.model_validate(cell) for cell in row] for row in raw_terrain]

    layers = [
        LayerMasterSchema(
            id=layer.layer_id,
            name=layer.name,
            order=layer.display_order,
            category=layer.category,
        )
        for layer in get_masters_snapshot(db).layers
    ]

    map_objects = [
        MapObjectSchema.from_model(obj) for obj in list_sector_map_objects(db, sector.sector_id)
    ]

    return SectorMapResponse(
        sector_id=sector.sector_id,
        map_width=sector.map_width,
        map_height=sector.map_height,
        terrain_grid=terrain_grid,
        objects=map_objects,
        units=[],
        layers=layers,
    )
