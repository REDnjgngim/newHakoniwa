from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry, StaticPool

from app.core.db.base import Base
from app.core.db.session import get_db
from app.main import app
from app.realms.classic.masters.cache import reset_masters_cache
from app.realms.classic.seed import seed_classic
from app.realms.registry import register_all_realm_models
from tests.iocp_event_loop import (
    install_iocp_event_loop,
    uninstall_iocp_event_loop,
)

register_all_realm_models()


def pytest_configure(config: pytest.Config) -> None:
    """Windows サンドボックスで TestClient が socketpair 待ちでハングしないよう設定する。"""
    del config
    install_iocp_event_loop()


def pytest_unconfigure(config: pytest.Config) -> None:
    """テストセッション終了時にイベントループ生成関数を元の状態へ復元する。"""
    del config
    uninstall_iocp_event_loop()


@pytest.fixture(autouse=True)
def _reset_classic_masters_cache() -> Generator[None]:
    """テスト間でマスタキャッシュが残留しないよう前後でリセットする。"""
    reset_masters_cache()
    yield
    reset_masters_cache()


def _create_in_memory_engine() -> Engine:
    """テスト用のインメモリ SQLite エンジンを生成する。"""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(
        dbapi_connection: DBAPIConnection,
        _connection_record: ConnectionPoolEntry,
    ) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


@pytest.fixture
def db() -> Generator[Session]:
    """テストごとにクリーンなインメモリ DB セッションを提供する。"""
    engine = _create_in_memory_engine()
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def seeded_db(db: Session) -> Session:
    """クラシック箱庭の初期データをシード済みの DB セッションを提供する。"""
    seed_classic(db)
    return db


def _build_test_client(session: Session) -> Generator[TestClient]:
    def _override_get_db() -> Generator[Session]:
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def client(db: Session) -> Generator[TestClient]:
    """空のインメモリ DB を接続した TestClient を提供する。"""
    yield from _build_test_client(db)


@pytest.fixture
def seeded_client(seeded_db: Session) -> Generator[TestClient]:
    """シード済みインメモリ DB を接続した TestClient を提供する。"""
    yield from _build_test_client(seeded_db)
