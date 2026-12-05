from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.api.exception_handlers import register_exception_handlers
from app.core.config import get_settings
from app.realms.registry import REALMS


def create_app() -> FastAPI:
    """FastAPI アプリケーションを生成する。"""
    settings = get_settings()
    application = FastAPI(
        title="newHakoniwa Backend",
        version="0.1.0",
    )
    register_exception_handlers(application)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for realm in REALMS:
        application.include_router(realm.router)

    @application.get("/api/health")
    def health_check() -> dict[str, str]:
        """疎通確認用エンドポイント。"""
        return {"status": "ok"}

    return application


app = create_app()
