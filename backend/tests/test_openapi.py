import json
from pathlib import Path

from app.main import app
from app.realms.classic.config import CLASSIC_REALM_ID
from scripts.export_openapi import export_openapi


def test_openapi_contains_error_response_and_input_schemas() -> None:
    """OpenAPI スキーマに共通エラー型・入力専用型が含まれ、404/422 が参照することを確認する。"""
    schema = app.openapi()
    schemas = schema["components"]["schemas"]

    assert "ErrorDetailSchema" in schemas
    assert "ErrorResponseSchema" in schemas
    assert "ReservationCommandInput" in schemas
    assert "ClassicMastersResponse" in schemas
    assert "LayerMasterSchema" in schemas
    assert "MapObjectSchema" in schemas
    assert schemas["MapObjectSchema"]["properties"]["id"]["type"] == "integer"
    assert "LogItemSchema" in schemas
    assert "id" in schemas["LogItemSchema"]["properties"]
    assert schemas["LogItemSchema"]["properties"]["actionId"]["type"] == "integer"
    assert "SectorLogsResponse" in schemas
    assert "LayerSchema" not in schemas
    assert "HTTPValidationError" not in schemas

    assert schemas["ReservationCommandInput"].get("additionalProperties") is False
    input_props = schemas["ReservationCommandInput"]["properties"]
    assert "name" not in input_props
    assert "commandType" not in input_props

    get_masters = schema["paths"][f"/api/realms/{CLASSIC_REALM_ID}/masters"]["get"]
    assert get_masters["responses"]["404"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorResponseSchema"
    }

    put_commands = schema["paths"][
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/{{sector_id}}/commands"
    ]["put"]
    for status_code in ("404", "422"):
        response_schema = put_commands["responses"][status_code]["content"]["application/json"][
            "schema"
        ]
        assert response_schema == {"$ref": "#/components/schemas/ErrorResponseSchema"}

    advance_turn = schema["paths"][
        f"/api/realms/{CLASSIC_REALM_ID}/periods/{{period_no}}/debug/advance-turn"
    ]["post"]
    for status_code in ("404", "422"):
        response_schema = advance_turn["responses"][status_code]["content"]["application/json"][
            "schema"
        ]
        assert response_schema == {"$ref": "#/components/schemas/ErrorResponseSchema"}

    debug_reset = schema["paths"][
        f"/api/realms/{CLASSIC_REALM_ID}/periods/{{period_no}}/debug/reset"
    ]["post"]
    for status_code in ("404", "422"):
        response_schema = debug_reset["responses"][status_code]["content"]["application/json"][
            "schema"
        ]
        assert response_schema == {"$ref": "#/components/schemas/ErrorResponseSchema"}

    get_logs = schema["paths"][f"/api/realms/{CLASSIC_REALM_ID}/sectors/{{sector_id}}/logs"]["get"]
    for status_code in ("404", "422"):
        response_schema = get_logs["responses"][status_code]["content"]["application/json"][
            "schema"
        ]
        assert response_schema == {"$ref": "#/components/schemas/ErrorResponseSchema"}


def test_export_openapi_writes_valid_json(tmp_path: Path) -> None:
    """export_openapi が app.openapi() と一致する JSON を書き出すことを確認する。"""
    output_file = tmp_path / "nested" / "openapi.json"
    export_openapi(output_file)

    assert output_file.exists()
    loaded = json.loads(output_file.read_text(encoding="utf-8"))
    assert loaded == app.openapi()
