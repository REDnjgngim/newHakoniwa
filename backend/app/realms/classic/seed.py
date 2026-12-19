import argparse
import logging
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from pydantic import Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.api.schemas import CamelModel
from app.core.db.session import get_session_factory
from app.core.errors import NotFoundError
from app.realms.classic.config import (
    DEFAULT_ISLAND_NAME,
    DEFAULT_SECTOR_ID,
    TURN_INTERVAL_HOURS,
)
from app.realms.classic.masters.definitions import (
    COMMAND_MASTERS,
    LAYER_MASTERS,
    TERRAIN_MASTERS,
)
from app.realms.classic.masters.seed import upsert_masters
from app.realms.classic.objects.models import ClassicMapObject
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.reservations.models import ClassicCommandReservation
from app.realms.classic.reservations.schemas import CoordinateSchema
from app.realms.classic.sectors.island_generator import (
    create_sector_from_generated_island,
    generate_new_island,
)
from app.realms.classic.sectors.models import ClassicSector
from app.realms.classic.sectors.schemas import SectorStatusSchema

DEV_SECTOR_JSON_PATH = Path(__file__).resolve().parent / "seed_data" / "dev_sector.json"

logger = logging.getLogger(__name__)


class _PeriodSeedData(CamelModel):
    realm_id: int
    period_no: int
    global_turn: int
    next_turn_at: datetime


class _ObjectSeedData(CamelModel):
    coordinate: CoordinateSchema
    layer_id: int = 10
    object_type: str
    scale: int | None = None
    level: int | None = None


class _SectorSeedData(CamelModel):
    sector_id: int
    map_width: int
    map_height: int
    is_torus: bool
    status: SectorStatusSchema
    objects: list[_ObjectSeedData] = Field(default_factory=list)
    terrain_grid: list[list[dict[str, object]]]


class DevSeedPayload(CamelModel):
    """開発用シード JSON の検証スキーマ。"""

    period: _PeriodSeedData
    sector: _SectorSeedData


def _create_sector_with_objects(
    db: Session,
    period_id: int,
    sector_data: _SectorSeedData,
) -> ClassicSector:
    """シード定義からセクターと初期オブジェクトを生成して DB セッションへ追加する。"""
    sector = ClassicSector(
        sector_id=sector_data.sector_id,
        period_id=period_id,
        map_width=sector_data.map_width,
        map_height=sector_data.map_height,
        is_torus=sector_data.is_torus,
        terrain_grid=sector_data.terrain_grid,
        **sector_data.status.model_dump(),
    )
    db.add(sector)
    db.flush()
    for obj in sector_data.objects:
        db.add(
            ClassicMapObject(
                object_id=str(uuid4()),
                sector_id=sector.sector_id,
                layer_id=obj.layer_id,
                coord_x=obj.coordinate.x,
                coord_y=obj.coordinate.y,
                object_type=obj.object_type,
                scale=obj.scale,
                level=obj.level,
            )
        )
    return sector


def seed_classic(db: Session, seed_path: Path = DEV_SECTOR_JSON_PATH) -> None:
    """クラシック箱庭のマスタと開発用初期データを冪等にシードする。"""
    upsert_masters(db)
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
        sector = _create_sector_with_objects(db, period.period_id, sector_data)
        logger.info(
            "開発用セクターを作成しました（sector_id=%d, name=%s, オブジェクト:%d件）。",
            sector.sector_id,
            sector.name,
            len(sector_data.objects),
        )
    else:
        logger.info(
            "開発用セクターは既に存在するためスキップしました（sector_id=%d, name=%s）。",
            existing_sector.sector_id,
            existing_sector.name,
        )

    db.commit()
    logger.info("クラシック箱庭のシード処理が完了しました。")


def reset_classic_period(
    db: Session,
    realm_id: int,
    period_no: int,
    *,
    rng: random.Random | None = None,
    now: datetime | None = None,
) -> ClassicPeriod:
    """指定開催のセクター・オブジェクト・予約を削除し、Turn 0 と新しい島で初期化する。"""
    period = db.scalar(
        select(ClassicPeriod).where(
            ClassicPeriod.realm_id == realm_id,
            ClassicPeriod.period_no == period_no,
        )
    )
    if period is None:
        raise NotFoundError("指定された開催が見つかりません")

    upsert_masters(db)

    existing_sectors = list(
        db.scalars(select(ClassicSector).where(ClassicSector.period_id == period.period_id)).all()
    )
    island_name = DEFAULT_ISLAND_NAME
    sector_ids: list[int] = []
    for existing in existing_sectors:
        sector_ids.append(existing.sector_id)
        if existing.sector_id == DEFAULT_SECTOR_ID and existing.name:
            island_name = existing.name

    if sector_ids:
        db.execute(
            delete(ClassicCommandReservation).where(
                ClassicCommandReservation.sector_id.in_(sector_ids)
            )
        )
        db.execute(delete(ClassicMapObject).where(ClassicMapObject.sector_id.in_(sector_ids)))
        db.execute(delete(ClassicSector).where(ClassicSector.sector_id.in_(sector_ids)))
        db.flush()

    current_time = now or datetime.now(UTC)
    period.global_turn = 0
    period.next_turn_at = current_time + timedelta(hours=TURN_INTERVAL_HOURS)

    island = generate_new_island(name=island_name, rank=1, rng=rng)
    sector = create_sector_from_generated_island(
        db,
        period_id=period.period_id,
        sector_id=DEFAULT_SECTOR_ID,
        island=island,
    )
    db.flush()
    logger.info(
        "開催を Turn 0 へリセットし、新しい島を生成しました"
        "（realm_id=%d, period_no=%d, sector_id=%d, name=%s）。",
        realm_id,
        period_no,
        sector.sector_id,
        sector.name,
    )
    return period


def _main() -> None:
    parser = argparse.ArgumentParser(description="クラシック箱庭シード・初期化CLI")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="既存の開催・島・オブジェクト・予約を削除し、Turn 0 と新しい島へリセットする",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    session_factory = get_session_factory()
    with session_factory() as session:
        if args.reset:
            payload = DevSeedPayload.model_validate_json(
                DEV_SECTOR_JSON_PATH.read_text(encoding="utf-8")
            )
            existing_period = session.scalar(
                select(ClassicPeriod).where(
                    ClassicPeriod.realm_id == payload.period.realm_id,
                    ClassicPeriod.period_no == payload.period.period_no,
                )
            )
            if existing_period is None:
                seed_classic(session)
            reset_classic_period(
                session,
                payload.period.realm_id,
                payload.period.period_no,
            )
            session.commit()
        else:
            seed_classic(session)


if __name__ == "__main__":
    _main()
