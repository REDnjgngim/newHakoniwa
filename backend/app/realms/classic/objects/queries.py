from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.realms.classic.objects.models import ClassicMapObject


def list_sector_map_objects(db: Session, sector_id: int) -> list[ClassicMapObject]:
    """指定セクターのマップオブジェクトを表示・座標昇順で取得する。"""
    return list(
        db.scalars(
            select(ClassicMapObject)
            .where(ClassicMapObject.sector_id == sector_id)
            .order_by(
                ClassicMapObject.layer_id.asc(),
                ClassicMapObject.coord_y.asc(),
                ClassicMapObject.coord_x.asc(),
            )
        ).all()
    )


def list_sectors_map_objects(
    db: Session,
    sector_ids: Sequence[int],
) -> list[ClassicMapObject]:
    """複数セクターのマップオブジェクトを一括取得する。"""
    if not sector_ids:
        return []
    return list(
        db.scalars(
            select(ClassicMapObject)
            .where(ClassicMapObject.sector_id.in_(sector_ids))
            .order_by(
                ClassicMapObject.sector_id.asc(),
                ClassicMapObject.layer_id.asc(),
                ClassicMapObject.coord_y.asc(),
                ClassicMapObject.coord_x.asc(),
            )
        ).all()
    )
