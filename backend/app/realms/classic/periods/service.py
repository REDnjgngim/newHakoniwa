import logging
import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.realms.classic.config import (
    DEFAULT_ISLAND_NAME,
    DEFAULT_SECTOR_ID,
    TURN_INTERVAL_HOURS,
)
from app.realms.classic.engine.runner import advance_period_turn
from app.realms.classic.logs.models import ClassicLog
from app.realms.classic.masters.seed import upsert_masters
from app.realms.classic.objects.models import ClassicMapObject
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.periods.queries import get_period_or_raise
from app.realms.classic.periods.schemas import PeriodStateResponse
from app.realms.classic.reservations.models import ClassicCommandReservation
from app.realms.classic.sectors.island_generator import (
    create_sector_from_generated_island,
    generate_new_island,
)
from app.realms.classic.sectors.models import ClassicSector

logger = logging.getLogger(__name__)


def get_period_state(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """指定された開催（period）の状態を取得する。"""
    period = get_period_or_raise(db, realm_id, period_no)
    return PeriodStateResponse.model_validate(period)


def advance_turn(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """開発用: 指定された開催（period）のターンを 1 ターン進める。"""
    period = advance_period_turn(db, realm_id, period_no)
    return PeriodStateResponse.model_validate(period)


def reset_classic_period(
    db: Session,
    realm_id: int,
    period_no: int,
    *,
    rng: random.Random | None = None,
    now: datetime | None = None,
) -> ClassicPeriod:
    """指定開催のセクター・オブジェクト・予約を削除し、Turn 0 と新しい島で初期化する。"""
    period = get_period_or_raise(db, realm_id, period_no)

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
        # SQLite で外部キー制約が無効な場合でも旧ログが残らないよう明示削除する
        db.execute(delete(ClassicLog).where(ClassicLog.sector_id.in_(sector_ids)))
        db.execute(delete(ClassicSector).where(ClassicSector.sector_id.in_(sector_ids)))
        db.flush()

    current_time = now or datetime.now(UTC)
    period.global_turn = 0
    period.next_turn_at = current_time + timedelta(hours=TURN_INTERVAL_HOURS)

    island = generate_new_island(name=island_name, rank=1, rng=rng)
    max_db_object_id = db.scalar(select(func.max(ClassicMapObject.object_id))) or 0
    starting_object_id = max_db_object_id + 1
    sector = create_sector_from_generated_island(
        db,
        period_id=period.period_id,
        sector_id=DEFAULT_SECTOR_ID,
        island=island,
        starting_object_id=starting_object_id,
    )
    period.next_object_id = starting_object_id + len(island.objects)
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


def debug_reset_period(db: Session, realm_id: int, period_no: int) -> PeriodStateResponse:
    """デバッグ用: 指定された開催のターンを 0 にリセットし、新しい島を再生成する。"""
    period = reset_classic_period(db, realm_id, period_no)
    return PeriodStateResponse.model_validate(period)
