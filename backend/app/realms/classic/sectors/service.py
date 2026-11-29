from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.realms.classic.masters.models import ClassicLayerMaster
from app.realms.classic.reservations.service import list_reservation_commands
from app.realms.classic.sectors import terrain_store
from app.realms.classic.sectors.queries import get_sector_or_raise
from app.realms.classic.sectors.schemas import (
    LayerSchema,
    SectorMapResponse,
    SectorOverviewResponse,
    SectorStatusSchema,
    TerrainCellSchema,
)


def get_sector_overview(db: Session, sector_id: int) -> SectorOverviewResponse:
    """セクターのステータスと予約コマンド一覧を取得する。"""
    sector = get_sector_or_raise(db, sector_id)
    commands = list_reservation_commands(db, sector_id)

    return SectorOverviewResponse(
        sector_id=sector.sector_id,
        status=SectorStatusSchema.model_validate(sector),
        commands=commands,
    )


def get_sector_map(db: Session, sector_id: int) -> SectorMapResponse:
    """セクターのマップ本体を取得する。"""
    sector = get_sector_or_raise(db, sector_id)

    raw_terrain = terrain_store.load_terrain(db, sector_id)
    if raw_terrain is None:
        raise NotFoundError("指定されたセクターの地形データが見つかりません")

    terrain_grid = [[TerrainCellSchema.model_validate(cell) for cell in row] for row in raw_terrain]

    layers = [
        LayerSchema(
            id=layer.layer_id,
            name=layer.name,
            order=layer.display_order,
            category=layer.category,
        )
        for layer in db.scalars(
            select(ClassicLayerMaster).order_by(ClassicLayerMaster.display_order.asc())
        ).all()
    ]

    return SectorMapResponse(
        sector_id=sector.sector_id,
        map_width=sector.map_width,
        map_height=sector.map_height,
        terrain_grid=terrain_grid,
        objects=[],
        units=[],
        layers=layers,
    )
