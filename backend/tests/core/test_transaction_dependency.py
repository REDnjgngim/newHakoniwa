from collections.abc import Generator
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.api.dependencies import DbTransactionSession, get_db_transaction
from app.core.db.session import get_db


def test_get_db_transaction_commits_on_success() -> None:
    """正常終了時に commit が呼ばれ、rollback が呼ばれないことを確認する。"""
    mock_db = MagicMock(spec=Session)

    gen = get_db_transaction(mock_db)
    yielded = next(gen)
    assert yielded is mock_db

    with pytest.raises(StopIteration):
        next(gen)

    mock_db.commit.assert_called_once_with()
    mock_db.rollback.assert_not_called()


def test_get_db_transaction_rolls_back_and_reraises_on_exception() -> None:
    """例外送出時に rollback が呼ばれ、例外が再送出されることを確認する。"""
    mock_db = MagicMock(spec=Session)

    gen = get_db_transaction(mock_db)
    next(gen)

    with pytest.raises(RuntimeError, match="boom"):
        gen.throw(RuntimeError("boom"))

    mock_db.rollback.assert_called_once_with()
    mock_db.commit.assert_not_called()


def test_get_db_transaction_works_with_get_db_override() -> None:
    """get_db の dependency_overrides のみで commit / rollback することを確認する。"""
    test_app = FastAPI()
    mock_db = MagicMock(spec=Session)

    @test_app.post("/ok")
    def _ok_endpoint(db: DbTransactionSession) -> dict[str, bool]:
        assert db is mock_db
        return {"ok": True}

    @test_app.post("/fail")
    def _fail_endpoint(db: DbTransactionSession) -> dict[str, bool]:
        assert db is mock_db
        raise ValueError("fail")

    def _override_get_db() -> Generator[Session]:
        yield mock_db

    test_app.dependency_overrides[get_db] = _override_get_db

    with TestClient(test_app, raise_server_exceptions=False) as client:
        ok_res = client.post("/ok")
        assert ok_res.status_code == 200
        assert mock_db.commit.call_count == 1
        assert mock_db.rollback.call_count == 0

        fail_res = client.post("/fail")
        assert fail_res.status_code == 500
        assert mock_db.commit.call_count == 1
        assert mock_db.rollback.call_count == 1
