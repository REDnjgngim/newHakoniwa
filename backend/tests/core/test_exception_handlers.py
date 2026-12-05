import logging

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, field_validator

from app.core.api.exception_handlers import register_exception_handlers
from app.core.errors import DomainValidationError, NotFoundError


class _SamplePayload(BaseModel):
    count: int

    @field_validator("count")
    @classmethod
    def _must_be_positive(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("count must be positive")
        return value


def _create_test_client(raise_server_exceptions: bool = True) -> TestClient:
    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/not-found")
    def _not_found() -> None:
        raise NotFoundError("対象が存在しません")

    @test_app.get("/not-found-empty")
    def _not_found_empty() -> None:
        raise NotFoundError("")

    @test_app.get("/domain-no-index")
    def _domain_no_index() -> None:
        raise DomainValidationError("TOO_MANY_COMMANDS", "コマンドが多すぎます")

    @test_app.get("/domain-with-index")
    def _domain_with_index() -> None:
        raise DomainValidationError("COORDINATE_REQUIRED", "座標が必要です", index=0)

    @test_app.post("/request-validation")
    def _request_validation(payload: _SamplePayload) -> dict[str, int]:
        return {"count": payload.count}

    @test_app.get("/http-bad-request")
    def _http_bad_request() -> None:
        raise HTTPException(status_code=400, detail="不正なパラメータです")

    @test_app.get("/http-dict-detail")
    def _http_dict_detail() -> None:
        raise HTTPException(status_code=409, detail={"reason": "conflict"})

    @test_app.get("/http-custom-status")
    def _http_custom_status() -> None:
        raise HTTPException(status_code=418, detail="teapot")

    @test_app.get("/unexpected-error")
    def _unexpected_error() -> None:
        raise RuntimeError("boom")

    return TestClient(test_app, raise_server_exceptions=raise_server_exceptions)


def test_not_found_error_response() -> None:
    client = _create_test_client()

    res = client.get("/not-found")
    assert res.status_code == 404
    assert res.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "対象が存在しません",
        }
    }

    empty_res = client.get("/not-found-empty")
    assert empty_res.status_code == 404
    assert empty_res.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "リソースが見つかりません",
        }
    }


def test_domain_validation_error_response() -> None:
    client = _create_test_client()

    no_index = client.get("/domain-no-index")
    assert no_index.status_code == 422
    assert no_index.json() == {
        "error": {
            "code": "TOO_MANY_COMMANDS",
            "message": "コマンドが多すぎます",
        }
    }

    with_index = client.get("/domain-with-index")
    assert with_index.status_code == 422
    assert with_index.json() == {
        "error": {
            "code": "COORDINATE_REQUIRED",
            "message": "座標が必要です",
            "details": {"index": 0},
        }
    }


def test_request_validation_error_response_with_ctx_value_error() -> None:
    client = _create_test_client()

    # ValueError が ctx に含まれる場合も JSON シリアライズできること
    res = client.post("/request-validation", json={"count": -1})
    assert res.status_code == 422
    body = res.json()
    assert body["error"]["code"] == "REQUEST_VALIDATION_ERROR"
    assert body["error"]["message"] == "リクエストの形式が不正です"
    errors = body["error"]["details"]["errors"]
    assert isinstance(errors, list)
    assert len(errors) == 1
    assert errors[0]["loc"] == ["body", "count"]
    assert "positive" in errors[0]["msg"]
    assert errors[0]["type"] == "value_error"


def test_http_exception_response() -> None:
    client = _create_test_client()

    bad_req = client.get("/http-bad-request")
    assert bad_req.status_code == 400
    assert bad_req.json() == {
        "error": {
            "code": "BAD_REQUEST",
            "message": "不正なパラメータです",
        }
    }

    dict_detail = client.get("/http-dict-detail")
    assert dict_detail.status_code == 409
    assert dict_detail.json() == {
        "error": {
            "code": "CONFLICT",
            "message": "HTTPエラーが発生しました",
            "details": {"detail": {"reason": "conflict"}},
        }
    }

    custom_status = client.get("/http-custom-status")
    assert custom_status.status_code == 418
    assert custom_status.json() == {
        "error": {
            "code": "HTTP_418",
            "message": "teapot",
        }
    }

    method_not_allowed = client.post("/not-found")
    assert method_not_allowed.status_code == 405
    assert method_not_allowed.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_unexpected_exception_response(caplog: pytest.LogCaptureFixture) -> None:
    client = _create_test_client(raise_server_exceptions=False)

    with caplog.at_level(logging.ERROR):
        res = client.get("/unexpected-error")

    assert res.status_code == 500
    assert res.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "内部エラーが発生しました",
        }
    }
    assert any(
        record.levelno == logging.ERROR
        and "予期しないエラーが発生しました" in record.message
        and record.exc_info is not None
        for record in caplog.records
    )
