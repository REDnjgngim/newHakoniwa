from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.db.base import Base
from app.realms.classic.masters.cache import (
    ClassicMastersCache,
    get_masters_snapshot,
    invalidate_masters_cache,
)
from app.realms.classic.masters.definitions import COMMAND_MASTERS, LAYER_MASTERS, TERRAIN_MASTERS
from app.realms.classic.masters.models import ClassicCommandMaster, ClassicLayerMaster
from app.realms.classic.masters.seed import upsert_masters


def test_masters_cache_hits_and_refreshes_on_invalidate(seeded_db: Session) -> None:
    """2回目以降は DB クエリを再実行せず、invalidate 後に DB の変更が反映されることを確認する。"""
    select_statements: list[str] = []
    bind = seeded_db.get_bind()

    def _count_selects(
        _conn: object,
        _cursor: object,
        statement: str,
        _parameters: object,
        _context: object,
        _executemany: bool,
    ) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            select_statements.append(statement)

    event.listen(bind, "before_cursor_execute", _count_selects)
    try:
        first = get_masters_snapshot(seeded_db)
        assert len(first.terrains) == len(TERRAIN_MASTERS)
        assert len(first.layers) == len(LAYER_MASTERS)
        assert len(first.commands) == len(COMMAND_MASTERS)
        assert len(select_statements) == 3

        # 2回目はキャッシュヒットし、SELECT が増えない
        select_statements.clear()
        second = get_masters_snapshot(seeded_db)
        assert second is first
        assert len(select_statements) == 0

        # DB を直接更新しても invalidate 前はキャッシュが返り、SELECT も走らない
        leveling = seeded_db.get(ClassicCommandMaster, "LEVELING")
        assert leveling is not None
        leveling.name = "改名後の整地"
        seeded_db.commit()

        select_statements.clear()
        cached_before_invalidate = get_masters_snapshot(seeded_db)
        assert cached_before_invalidate.commands_by_code["LEVELING"].name == "整地"
        assert len(select_statements) == 0

        # invalidate 後のアクセスで再読込され、DB の変更が反映される
        invalidate_masters_cache()
        refreshed = get_masters_snapshot(seeded_db)
        assert refreshed is not first
        assert refreshed.commands_by_code["LEVELING"].name == "改名後の整地"
        assert len(select_statements) == 3
    finally:
        event.remove(bind, "before_cursor_execute", _count_selects)


def test_upsert_masters_invalidates_cache(seeded_db: Session) -> None:
    """upsert_masters 実行時に更新フラグが立ち、次回取得で最新マスタへ戻ることを確認する。"""
    command = seeded_db.get(ClassicCommandMaster, "LEVELING")
    assert command is not None
    command.name = "一時変更の整地"
    seeded_db.commit()
    invalidate_masters_cache()

    dirty = get_masters_snapshot(seeded_db)
    assert dirty.commands_by_code["LEVELING"].name == "一時変更の整地"

    upsert_masters(seeded_db)
    seeded_db.commit()

    restored = get_masters_snapshot(seeded_db)
    assert restored.commands_by_code["LEVELING"].name == "整地"


def test_snapshot_is_immutable_and_accessible_after_session_close(seeded_db: Session) -> None:
    """スナップショットが Session クローズ後も参照でき、辞書属性が変更不可であることを確認する。"""
    snapshot = get_masters_snapshot(seeded_db)
    seeded_db.close()

    assert snapshot.commands_by_code["LEVELING"].name == "整地"
    assert snapshot.command_has_coordinate["RECRUIT"] is False

    with pytest.raises(TypeError):
        snapshot.commands_by_code["LEVELING"] = snapshot.commands_by_code["RECRUIT"]  # type: ignore[index]


def test_masters_cache_orders_layers_by_display_order(seeded_db: Session) -> None:
    """レイヤーマスタが display_order 昇順でキャッシュされることを確認する。"""
    seeded_db.add(
        ClassicLayerMaster(
            layer_id=5,
            name="地下",
            category="underground",
            display_order=5,
        )
    )
    seeded_db.commit()

    snapshot = get_masters_snapshot(seeded_db)
    assert [layer.display_order for layer in snapshot.layers] == [5, 10]
    assert [layer.layer_id for layer in snapshot.layers] == [5, 10]


def test_masters_cache_is_thread_safe(tmp_path: Path) -> None:
    """複数スレッドから get_snapshot と invalidate を同時実行しても例外が起きないことを確認する。"""
    db_file = tmp_path / "thread_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with session_factory() as init_session:
        upsert_masters(init_session)
        init_session.commit()

    local_cache = ClassicMastersCache()

    def _worker(index: int) -> int:
        with session_factory() as thread_session:
            if index % 3 == 0:
                local_cache.invalidate()
            snap = local_cache.get_snapshot(thread_session)
            assert len(snap.commands) == len(COMMAND_MASTERS)
            return len(snap.terrains)

    try:
        with ThreadPoolExecutor(max_workers=6) as executor:
            results = list(executor.map(_worker, range(24)))
        assert all(count == len(TERRAIN_MASTERS) for count in results)
    finally:
        engine.dispose()
