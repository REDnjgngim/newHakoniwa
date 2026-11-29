from app.realms.classic import CLASSIC_REALM
from app.realms.definition import RealmDefinition

__all__ = [
    "REALMS",
    "RealmDefinition",
    "register_all_realm_models",
]

REALMS: tuple[RealmDefinition, ...] = (CLASSIC_REALM,)


def register_all_realm_models() -> None:
    """登録済み全 realm の SQLAlchemy モデルを Base.metadata へ登録する。"""
    for realm in REALMS:
        realm.register_models()
