from collections.abc import Mapping, Sequence

from sqlalchemy.orm import Session

from app.core.db.base import Base
from app.realms.classic.masters.cache import invalidate_masters_cache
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


def upsert_all(
    db: Session,
    model: type[Base],
    rows: Sequence[Mapping[str, object]],
) -> None:
    """指定されたマスタテーブルに初期データを冪等に upsert する。"""
    for row in rows:
        db.merge(model(**row))


def upsert_masters(db: Session) -> None:
    """地形・レイヤー・コマンドマスタを冪等に投入・更新する。"""
    upsert_all(db, ClassicTerrainMaster, TERRAIN_MASTERS)
    upsert_all(db, ClassicLayerMaster, LAYER_MASTERS)
    upsert_all(db, ClassicCommandMaster, COMMAND_MASTERS)
    db.flush()
    invalidate_masters_cache()
