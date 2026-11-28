from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.errors import DomainValidationError, NotFoundError


def _handle_not_found_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, NotFoundError)
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )


def _handle_domain_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainValidationError)
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "code": exc.code,
                "message": exc.message,
                "index": exc.index,
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """ドメイン例外を HTTP レスポンスへ変換するハンドラーを登録する。"""
    app.add_exception_handler(NotFoundError, _handle_not_found_error)
    app.add_exception_handler(DomainValidationError, _handle_domain_validation_error)
