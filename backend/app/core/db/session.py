from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry

from app.core.config import get_settings


def create_db_engine(database_url: str) -> Engine:
    """指定された URL から SQLAlchemy エンジンを生成する。"""
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(database_url, connect_args=connect_args)

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _enable_sqlite_foreign_keys(
            dbapi_connection: DBAPIConnection,
            _connection_record: ConnectionPoolEntry,
        ) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """指定されたエンジンに紐づくセッションファクトリを生成する。"""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@lru_cache
def get_engine() -> Engine:
    """設定に基づくデフォルトのエンジンを取得する。"""
    return create_db_engine(get_settings().database_url)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """デフォルトのセッションファクトリを取得する。"""
    return create_session_factory(get_engine())


def get_db() -> Generator[Session]:
    """FastAPI 用にリクエストごとの DB セッションを提供する。"""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
