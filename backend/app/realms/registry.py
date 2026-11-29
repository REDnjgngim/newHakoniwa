from app.realms.classic import CLASSIC_REALM
from app.realms.definition import RealmDefinition

__all__ = [
    "REALMS",
    "RealmDefinition",
    "get_realm_by_id",
    "register_all_realm_models",
]

REALMS: tuple[RealmDefinition, ...] = (CLASSIC_REALM,)


def get_realm_by_id(realm_id: int) -> RealmDefinition | None:
    """realm_id に一致する登録済み realm 定義を返す。"""
    return next((realm for realm in REALMS if realm.realm_id == realm_id), None)


def register_all_realm_models() -> None:
    """登録済み全 realm の SQLAlchemy モデルを Base.metadata へ登録する。"""
    for realm in REALMS:
        realm.register_models()
