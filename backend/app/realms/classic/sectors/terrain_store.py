from sqlalchemy import select
from sqlalchemy.orm import Session

from app.realms.classic.sectors.models import ClassicSector


def load_terrain(db: Session, sector_id: int) -> list[list[dict[str, object]]] | None:
    """セクターの地形グリッドを読み出す（将来の保存形式変更をここに閉じ込める）。"""
    return db.scalar(select(ClassicSector.terrain_grid).where(ClassicSector.sector_id == sector_id))
