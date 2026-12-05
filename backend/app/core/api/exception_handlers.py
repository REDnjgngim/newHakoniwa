import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.api.schemas import ErrorDetailSchema, ErrorResponseSchema
from app.core.errors import DomainValidationError, NotFoundError

logger = logging.getLogger(__name__)

_HTTP_STATUS_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "UNPROCESSABLE_ENTITY",
}


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: dict[str, object] | list[object] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponseSchema(
        error=ErrorDetailSchema(
            code=code,
            message=message,
            details=details,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(by_alias=True, exclude_none=True),
        headers=headers,
    )


def _handle_not_found_error(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, NotFoundError):
        raise exc
    message = str(exc) or "リソースが見つかりません"
    return _error_response(status_code=404, code="NOT_FOUND", message=message)


def _handle_domain_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, DomainValidationError):
        raise exc
    details: dict[str, object] | None = {"index": exc.index} if exc.index is not None else None
    return _error_response(
        status_code=422,
        code=exc.code,
        message=exc.message,
        details=details,
    )


def _handle_request_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    # ctx 等に JSON シリアライズ不可な例外インスタンスが含まれ得るため必要項目のみ抽出する
    errors: list[dict[str, object]] = [
        {
            "loc": list(err.get("loc", ())),
            "msg": str(err.get("msg", "")),
            "type": str(err.get("type", "")),
        }
        for err in exc.errors()
    ]
    return _error_response(
        status_code=422,
        code="REQUEST_VALIDATION_ERROR",
        message="リクエストの形式が不正です",
        details={"errors": errors},
    )


def _handle_http_exception(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        raise exc
    code = _HTTP_STATUS_CODES.get(exc.status_code, f"HTTP_{exc.status_code}")
    detail = exc.detail
    message = detail if isinstance(detail, str) and detail else "HTTPエラーが発生しました"

    details: dict[str, object] | None = None
    if isinstance(detail, (dict, list)):
        details = {"detail": detail}

    headers = dict(exc.headers) if exc.headers else None
    return _error_response(
        status_code=exc.status_code,
        code=code,
        message=message,
        details=details,
        headers=headers,
    )


def _handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "予期しないエラーが発生しました: %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return _error_response(
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="内部エラーが発生しました",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """例外を統一エラーレスポンスへ変換するハンドラーを登録する。"""
    app.add_exception_handler(NotFoundError, _handle_not_found_error)
    app.add_exception_handler(DomainValidationError, _handle_domain_validation_error)
    app.add_exception_handler(RequestValidationError, _handle_request_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected_exception)
