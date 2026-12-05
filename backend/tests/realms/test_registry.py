from app.core.db.base import Base
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.registry import REALMS, get_realm_by_id, register_all_realm_models


def test_realms_registry_contains_classic_realm() -> None:
    """REALMS レジストリにクラシック箱庭が登録されていることを確認する。"""
    assert len(REALMS) >= 1
    classic = next((realm for realm in REALMS if realm.realm_id == CLASSIC_REALM_ID), None)
    assert classic is not None
    assert classic.slug == "classic"
    assert classic.router.prefix == f"/api/realms/{CLASSIC_REALM_ID}"


def test_register_all_realm_models_populates_metadata() -> None:
    """register_all_realm_models が全テーブルを Base.metadata へ登録することを確認する。"""
    register_all_realm_models()
    expected_tables = {
        "classic_terrain_master",
        "classic_layer_master",
        "classic_command_master",
        "classic_periods",
        "classic_sectors",
        "classic_command_reservations",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_get_realm_by_id_returns_matching_realm_or_none() -> None:
    """get_realm_by_id が一致する realm 定義または None を返すことを確認する。"""
    classic = get_realm_by_id(CLASSIC_REALM_ID)
    assert classic is not None
    assert classic.realm_id == CLASSIC_REALM_ID
    assert classic.slug == "classic"

    assert get_realm_by_id(9999) is None
