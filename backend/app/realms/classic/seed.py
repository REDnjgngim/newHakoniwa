import logging
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.api.schemas import CamelModel
from app.core.db.base import Base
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
from app.realms.classic.schemas import SectorStatusSchema

DEV_SECTOR_JSON_PATH = Path(__file__).resolve().parent / "seed_data" / "dev_sector.json"

logger = logging.getLogger(__name__)


class _PeriodSeedData(CamelModel):
    realm_id: int
    period_no: int
    global_turn: int
    next_turn_at: datetime


class _SectorSeedData(CamelModel):
    sector_id: int
    map_width: int
    map_height: int
    is_torus: bool
    status: SectorStatusSchema
    terrain_grid: list[list[dict[str, object]]]


class DevSeedPayload(CamelModel):
    """開発用シード JSON の検証スキーマ。"""

    period: _PeriodSeedData
    sector: _SectorSeedData


def _upsert_all(
    db: Session,
    model: type[Base],
    rows: Sequence[Mapping[str, object]],
) -> None:
    for row in rows:
        db.merge(model(**row))


def _upsert_masters(db: Session) -> None:
    """地形・レイヤー・コマンドマスタを冪等に投入・更新する。"""
    _upsert_all(db, ClassicTerrainMaster, TERRAIN_MASTERS)
    _upsert_all(db, ClassicLayerMaster, LAYER_MASTERS)
    _upsert_all(db, ClassicCommandMaster, COMMAND_MASTERS)


def seed_classic(db: Session, seed_path: Path = DEV_SECTOR_JSON_PATH) -> None:
    """クラシック箱庭のマスタと開発用初期データを冪等にシードする。"""
    _upsert_masters(db)
    logger.info(
        "マスタを同期しました（地形:%d件, レイヤー:%d件, コマンド:%d件）。",
        len(TERRAIN_MASTERS),
        len(LAYER_MASTERS),
        len(COMMAND_MASTERS),
    )

    payload = DevSeedPayload.model_validate_json(seed_path.read_text(encoding="utf-8"))
    period_data = payload.period
    sector_data = payload.sector

    period = db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == period_data.realm_id,
            ClassicPeriod.period_no == period_data.period_no,
        )
    )
    if period is None:
        period = ClassicPeriod(
            realm_id=period_data.realm_id,
            period_no=period_data.period_no,
            global_turn=period_data.global_turn,
            next_turn_at=period_data.next_turn_at,
        )
        db.add(period)
        db.flush()
        logger.info(
            "開催データを作成しました（realm_id=%d, period_no=%d）。",
            period.realm_id,
            period.period_no,
        )
    else:
        logger.info(
            "開催データは既に存在するためスキップしました（realm_id=%d, period_no=%d）。",
            period.realm_id,
            period.period_no,
        )

    existing_sector = db.get(ClassicSector, sector_data.sector_id)
    if existing_sector is None:
        sector = ClassicSector(
            sector_id=sector_data.sector_id,
            period_id=period.period_id,
            map_width=sector_data.map_width,
            map_height=sector_data.map_height,
            is_torus=sector_data.is_torus,
            terrain_grid=sector_data.terrain_grid,
            **sector_data.status.model_dump(),
        )
        db.add(sector)
        logger.info(
            "開発用セクターを作成しました（sector_id=%d, name=%s）。",
            sector.sector_id,
            sector.name,
        )
    else:
        logger.info(
            "開発用セクターは既に存在するためスキップしました（sector_id=%d, name=%s）。",
            existing_sector.sector_id,
            existing_sector.name,
        )

    db.commit()
    logger.info("クラシック箱庭のシード処理が完了しました。")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    session_factory = get_session_factory()
    with session_factory() as session:
        seed_classic(session)
