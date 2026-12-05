from collections.abc import Generator

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.api.exception_handlers import register_exception_handlers
from app.core.db.session import get_db
from app.realms.classic import CLASSIC_REALM
from app.realms.classic.config import CLASSIC_REALM_ID

_DUMMY_REALM_ID = 9001


def _create_dummy_realm_router() -> APIRouter:
    """classic と同じサブルートを持つ検証用の 2 つ目の realm ルーターを生成する。"""
    dummy_router = APIRouter(prefix=f"/api/realms/{_DUMMY_REALM_ID}")

    @dummy_router.get("/masters")
    def get_dummy_masters() -> dict[str, int]:
        return {"realmId": _DUMMY_REALM_ID}

    @dummy_router.get("/periods/{period_no}")
    def get_dummy_period(period_no: int) -> dict[str, int]:
        return {"realmId": _DUMMY_REALM_ID, "periodNo": period_no}

    return dummy_router


@pytest.mark.parametrize("classic_first", [True, False])
def test_multiple_realm_routers_do_not_conflict(
    seeded_db: Session,
    classic_first: bool,
) -> None:
    """登録順に関わらず複数 realm ルーターを併設しても衝突せず両方 200 を返すことを確認する。"""
    test_app = FastAPI()
    register_exception_handlers(test_app)

    def _override_get_db() -> Generator[Session]:
        yield seeded_db

    test_app.dependency_overrides[get_db] = _override_get_db

    dummy_router = _create_dummy_realm_router()
    routers = (
        [CLASSIC_REALM.router, dummy_router]
        if classic_first
        else [dummy_router, CLASSIC_REALM.router]
    )
    for router in routers:
        test_app.include_router(router)

    with TestClient(test_app) as client:
        classic_masters = client.get(f"/api/realms/{CLASSIC_REALM_ID}/masters")
        assert classic_masters.status_code == 200
        assert "terrains" in classic_masters.json()

        dummy_masters = client.get(f"/api/realms/{_DUMMY_REALM_ID}/masters")
        assert dummy_masters.status_code == 200
        assert dummy_masters.json() == {"realmId": _DUMMY_REALM_ID}

        classic_period = client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/1")
        assert classic_period.status_code == 200
        assert classic_period.json()["realmId"] == CLASSIC_REALM_ID

        dummy_period = client.get(f"/api/realms/{_DUMMY_REALM_ID}/periods/1")
        assert dummy_period.status_code == 200
        assert dummy_period.json() == {"realmId": _DUMMY_REALM_ID, "periodNo": 1}

        unregistered = client.get("/api/realms/9999/masters")
        assert unregistered.status_code == 404
        assert unregistered.json()["error"]["code"] == "NOT_FOUND"
        assert "details" not in unregistered.json()["error"]
