from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.router import router as classic_router
from app.realms.definition import RealmDefinition


def register_models() -> None:
    """クラシック箱庭の SQLAlchemy モデルを Base.metadata へ登録する。"""
    import app.realms.classic.logs.models  # noqa: F401
    import app.realms.classic.masters.models  # noqa: F401
    import app.realms.classic.objects.models  # noqa: F401
    import app.realms.classic.periods.models  # noqa: F401
    import app.realms.classic.reservations.models  # noqa: F401
    import app.realms.classic.sectors.models  # noqa: F401


CLASSIC_REALM = RealmDefinition(
    realm_id=CLASSIC_REALM_ID,
    slug="classic",
    router=classic_router,
    register_models=register_models,
)
