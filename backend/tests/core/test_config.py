import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.main import create_app


def test_settings_cors_origins_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """CORS_ORIGINS 未指定時は開発用オリジンがデフォルトになることを確認する。"""
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_settings_cors_origins_parses_comma_separated_and_json_array(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CORS_ORIGINS がカンマ区切り・JSON配列・空文字を正しくパースできることを確認する。"""
    monkeypatch.setenv("CORS_ORIGINS", "https://a.example.com, https://b.example.com ")
    csv_settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert csv_settings.cors_origins == [
        "https://a.example.com",
        "https://b.example.com",
    ]

    monkeypatch.setenv("CORS_ORIGINS", '["https://json1.example.com", "https://json2.example.com"]')
    json_settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert json_settings.cors_origins == [
        "https://json1.example.com",
        "https://json2.example.com",
    ]

    monkeypatch.setenv("CORS_ORIGINS", "   ")
    empty_settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert empty_settings.cors_origins == []


def test_settings_cors_origins_rejects_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    """不正な JSON 配列の CORS_ORIGINS を拒否することを確認する。"""
    monkeypatch.setenv("CORS_ORIGINS", "[123, true]")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_cors_middleware_uses_settings_origins(monkeypatch: pytest.MonkeyPatch) -> None:
    """create_app が Settings.cors_origins を CORS ミドルウェアへ適用することを確認する。"""
    monkeypatch.setenv("CORS_ORIGINS", "https://allowed.example.com")
    get_settings.cache_clear()
    try:
        test_app = create_app()
        client = TestClient(test_app)

        allowed_res = client.get(
            "/api/health",
            headers={"Origin": "https://allowed.example.com"},
        )
        assert allowed_res.status_code == 200
        assert (
            allowed_res.headers.get("access-control-allow-origin") == "https://allowed.example.com"
        )

        denied_res = client.get(
            "/api/health",
            headers={"Origin": "https://denied.example.com"},
        )
        assert denied_res.status_code == 200
        assert "access-control-allow-origin" not in denied_res.headers
    finally:
        get_settings.cache_clear()
