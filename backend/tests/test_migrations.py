from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine

from alembic import command
from app.core.config import get_settings
from app.core.db.base import Base
from app.realms.registry import register_all_realm_models

register_all_realm_models()


def test_alembic_migrations_match_models(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """alembic upgrade head の結果が SQLAlchemy モデル定義と一致することを確認する。"""
    db_path = tmp_path / "migration_check.db"
    database_url = f"sqlite:///{db_path.as_posix()}"

    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()

    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", database_url)

    try:
        command.upgrade(alembic_cfg, "head")

        engine = create_engine(database_url)
        try:
            with engine.connect() as connection:
                migration_context = MigrationContext.configure(connection)
                diffs = compare_metadata(migration_context, Base.metadata)
        finally:
            engine.dispose()
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()

    assert diffs == []
