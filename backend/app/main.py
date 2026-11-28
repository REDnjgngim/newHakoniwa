from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.api.exception_handlers import register_exception_handlers
from app.realms.classic.router import router as classic_router


def create_app() -> FastAPI:
    """FastAPI アプリケーションを生成する。"""
    application = FastAPI(
        title="newHakoniwa Backend",
        version="0.1.0",
    )
    register_exception_handlers(application)

    # ローカル開発時にフロントエンド（Vite）からのアクセスを許可する
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(classic_router)

    @application.get("/api/health")
    def health_check() -> dict[str, str]:
        """疎通確認用エンドポイント。"""
        return {"status": "ok"}

    return application


app = create_app()
