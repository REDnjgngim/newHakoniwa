from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.masters.models import ClassicLayerMaster
from app.realms.classic.periods.models import ClassicPeriod
from app.realms.classic.reservations.models import ClassicCommandReservation
from app.realms.classic.sectors.models import ClassicSector


def _command_payload(
    command_id: str,
    command_code: str = "LEVELING",
    coordinate: dict[str, int] | None = None,
    *,
    summary_text: str | None = None,
    params: dict[str, bool | int | float | str] | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "id": command_id,
        "commandCode": command_code,
        "estimatedTurn": 1,
        "estimatedFundsDelta": -100,
    }
    if coordinate is not None:
        payload["coordinate"] = coordinate
    if summary_text is not None:
        payload["summaryText"] = summary_text
    if params is not None:
        payload["params"] = params
    return payload


def test_get_period_state_returns_200_and_404_cases(seeded_client: TestClient) -> None:
    """開催状態取得の正常系と 404 系（存在しない period / realm 違い）を確認する。"""
    response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/1")
    assert response.status_code == 200
    body = response.json()
    assert body["realmId"] == CLASSIC_REALM_ID
    assert body["periodNo"] == 1
    assert isinstance(body["globalTurn"], int)
    assert isinstance(body["nextTurnAt"], str)

    missing_period = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/999")
    assert missing_period.status_code == 404
    assert missing_period.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in missing_period.json()["error"]

    wrong_realm = seeded_client.get("/api/realms/9999/periods/1")
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in wrong_realm.json()["error"]


def test_get_sector_overview_returns_status_and_excludes_none(
    seeded_client: TestClient,
) -> None:
    """セクター取得で status が返り、404 系や None 項目除外が機能することを確認する。"""
    response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1")
    assert response.status_code == 200
    body = response.json()
    assert body["sectorId"] == 1
    assert body["status"]["name"] == "Nepthune島"
    assert body["commands"] == []

    missing_sector = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/999")
    assert missing_sector.status_code == 404
    assert missing_sector.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in missing_sector.json()["error"]

    wrong_realm = seeded_client.get("/api/realms/9999/sectors/1")
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in wrong_realm.json()["error"]


def test_get_sector_map_returns_camel_case_and_ordered_layers(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """マップ取得で terrainGrid が camelCase になり、layers が order 順になることを確認する。"""
    sector = seeded_db.get(ClassicSector, 1)
    assert sector is not None
    updated_grid = [row[:] for row in sector.terrain_grid]
    updated_grid[0][0] = {"type": "plains", "has_impact_mark": True}
    sector.terrain_grid = updated_grid
    seeded_db.add(
        ClassicLayerMaster(
            layer_id=5,
            name="地下",
            category="underground",
            display_order=5,
        )
    )
    seeded_db.commit()

    response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/map")
    assert response.status_code == 200
    body = response.json()
    assert body["sectorId"] == 1
    assert body["mapWidth"] == 12
    assert body["mapHeight"] == 12

    first_cell = body["terrainGrid"][0][0]
    assert first_cell["type"] == "plains"
    assert first_cell["hasImpactMark"] is True
    assert "has_impact_mark" not in first_cell

    layers = body["layers"]
    assert [layer["order"] for layer in layers] == sorted(layer["order"] for layer in layers)
    assert [layer["id"] for layer in layers] == [5, 10]

    objects = body["objects"]
    assert len(objects) == 7
    first_town = next(obj for obj in objects if obj["coordinate"] == {"x": 2, "y": 2})
    assert first_town["layerId"] == 10
    assert first_town["objectType"] == "town"
    assert first_town["scale"] == 12000
    assert isinstance(first_town["id"], int) and not isinstance(first_town["id"], bool)
    assert first_town["id"] >= 1
    assert "object_type" not in first_town

    missing_map = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/999/map")
    assert missing_map.status_code == 404
    assert missing_map.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in missing_map.json()["error"]

    wrong_realm = seeded_client.get("/api/realms/9999/sectors/1/map")
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in wrong_realm.json()["error"]


def test_put_and_get_commands_preserve_order_master_fields_and_clear(
    seeded_client: TestClient,
) -> None:
    """予約保存・取得で順序・マスタ補完・None 除外・空配列全削除が正しく動くことを確認する。"""
    payload = {
        "commands": [
            _command_payload(
                "cmd-2",
                "RECRUIT",
                coordinate=None,
            ),
            _command_payload(
                "cmd-1",
                "LEVELING_FAST",
                coordinate={"x": 2, "y": 3},
                summary_text="(2,3) へ地ならし",
                params={"target": "plains"},
            ),
        ]
    }
    put_response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=payload,
    )
    assert put_response.status_code == 200
    saved = put_response.json()["commands"]
    assert [cmd["id"] for cmd in saved] == ["cmd-2", "cmd-1"]
    assert saved[0]["name"] == "誘致活動"
    assert saved[0]["commandType"] == "normal"
    assert "coordinate" not in saved[0]
    assert "summaryText" not in saved[0]
    assert "params" not in saved[0]
    assert saved[1]["name"] == "地ならし"
    assert saved[1]["commandType"] == "fast"
    assert saved[1]["coordinate"] == {"x": 2, "y": 3}

    get_response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1")
    assert get_response.status_code == 200
    assert get_response.json()["commands"] == saved

    clear_response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json={"commands": []},
    )
    assert clear_response.status_code == 200
    assert clear_response.json() == {"commands": []}

    after_clear = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1")
    assert after_clear.status_code == 200
    assert after_clear.json()["commands"] == []


def test_put_commands_validation_error_format_and_rollback(
    seeded_client: TestClient,
) -> None:
    """検証エラー時の 422 error 形式と、既存予約のロールバック保持を確認する。"""
    initial_payload = {
        "commands": [
            _command_payload("keep-1", "RECRUIT"),
        ]
    }
    initial_response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=initial_payload,
    )
    assert initial_response.status_code == 200

    invalid_payload = {
        "commands": [
            _command_payload("new-1", "RECRUIT"),
            _command_payload("new-2", "LEVELING", coordinate={"x": 99, "y": 0}),
        ]
    }
    error_response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=invalid_payload,
    )
    assert error_response.status_code == 422
    error = error_response.json()["error"]
    assert error["code"] == "COORDINATE_OUT_OF_RANGE"
    assert isinstance(error["message"], str)
    assert error["details"] == {"index": 1}

    after_error = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1")
    assert after_error.status_code == 200
    assert [cmd["id"] for cmd in after_error.json()["commands"]] == ["keep-1"]

    missing_sector = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/999/commands",
        json={"commands": []},
    )
    assert missing_sector.status_code == 404
    assert missing_sector.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in missing_sector.json()["error"]

    wrong_realm = seeded_client.put(
        "/api/realms/9999/sectors/1/commands",
        json={"commands": []},
    )
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in wrong_realm.json()["error"]


def test_put_commands_accepts_input_without_name_and_command_type(
    seeded_client: TestClient,
) -> None:
    """name / commandType を省略した入力でも保存でき、マスタ由来の値が返ることを確認する。"""
    payload = {
        "commands": [
            {
                "id": "omit-fields-1",
                "commandCode": "LEVELING_FAST",
                "coordinate": {"x": 1, "y": 2},
                "estimatedTurn": 1,
                "estimatedFundsDelta": -100,
            }
        ]
    }
    response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=payload,
    )
    assert response.status_code == 200
    saved = response.json()["commands"]
    assert len(saved) == 1
    assert saved[0]["id"] == "omit-fields-1"
    assert saved[0]["name"] == "地ならし"
    assert saved[0]["commandType"] == "fast"


def test_put_commands_rejects_exceeding_max_length(seeded_client: TestClient) -> None:
    """id や summaryText が DB 列長の上限を超える場合に 422 が返ることを確認する。"""
    too_long_id_payload = {
        "commands": [
            {
                "id": "a" * 65,
                "commandCode": "RECRUIT",
                "estimatedTurn": 1,
                "estimatedFundsDelta": -100,
            }
        ]
    }
    id_response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=too_long_id_payload,
    )
    assert id_response.status_code == 422
    id_error = id_response.json()["error"]
    assert id_error["code"] == "REQUEST_VALIDATION_ERROR"
    assert isinstance(id_error["details"]["errors"], list)

    too_long_summary_payload = {
        "commands": [
            {
                "id": "valid-id",
                "commandCode": "RECRUIT",
                "summaryText": "x" * 256,
                "estimatedTurn": 1,
                "estimatedFundsDelta": -100,
            }
        ]
    }
    summary_response = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=too_long_summary_payload,
    )
    assert summary_response.status_code == 422
    summary_error = summary_response.json()["error"]
    assert summary_error["code"] == "REQUEST_VALIDATION_ERROR"
    assert isinstance(summary_error["details"]["errors"], list)


def test_sector_endpoints_reject_sector_belonging_to_another_realm(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """別 realm の period 配下にある sector へアクセスした場合にすべて 404 が返ることを確認する。"""
    other_realm_id = 9999
    other_period = ClassicPeriod(
        period_id=2,
        realm_id=other_realm_id,
        period_no=1,
        global_turn=1,
        next_turn_at=datetime(2026, 1, 1, 0, 0, tzinfo=UTC),
    )
    other_sector = ClassicSector(
        sector_id=2,
        period_id=2,
        map_width=12,
        map_height=12,
        is_torus=False,
        terrain_grid=[[{"type": "sea"} for _ in range(12)] for _ in range(12)],
        name="別ワールド島",
        rank=2,
        population=100,
        funds=500,
        food=300,
        area=10,
        farm=1,
        factory=0,
        mine=0,
        unemployed=10,
    )
    other_reservation = ClassicCommandReservation(
        sector_id=2,
        position=0,
        command_uid="other-realm-cmd",
        command_code="RECRUIT",
        estimated_turn=1,
        estimated_funds_delta=-100,
    )
    seeded_db.add(other_period)
    seeded_db.flush()
    seeded_db.add(other_sector)
    seeded_db.flush()
    seeded_db.add(other_reservation)
    seeded_db.commit()

    overview_res = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/2")
    assert overview_res.status_code == 404
    assert overview_res.json()["error"]["code"] == "NOT_FOUND"

    map_res = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/2/map")
    assert map_res.status_code == 404
    assert map_res.json()["error"]["code"] == "NOT_FOUND"

    put_res = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/2/commands",
        json={"commands": []},
    )
    assert put_res.status_code == 404
    assert put_res.json()["error"]["code"] == "NOT_FOUND"

    # 対象セクターの予約が変更されていないことを確認する
    remaining_commands = seeded_db.scalars(
        select(ClassicCommandReservation).where(ClassicCommandReservation.sector_id == 2)
    ).all()
    assert [cmd.command_uid for cmd in remaining_commands] == ["other-realm-cmd"]


def test_get_classic_masters_returns_200_and_404_for_unknown_realm(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """マスタ一覧取得が 200 で camelCase 応答を返し、不正 realm で 404 を返すことを確認する。"""
    seeded_db.add(
        ClassicLayerMaster(
            layer_id=5,
            name="地下",
            category="underground",
            display_order=5,
        )
    )
    seeded_db.commit()

    response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/masters")
    assert response.status_code == 200
    body = response.json()

    assert len(body["terrains"]) == 5
    assert {"terrainType": "sea", "name": "海"} in body["terrains"]

    layers = body["layers"]
    assert [layer["id"] for layer in layers] == [5, 10]
    assert [layer["order"] for layer in layers] == [5, 10]
    assert layers[0] == {"id": 5, "name": "地下", "order": 5, "category": "underground"}

    assert len(body["commands"]) == 11
    recruit = next(cmd for cmd in body["commands"] if cmd["commandCode"] == "RECRUIT")
    assert recruit == {
        "commandCode": "RECRUIT",
        "name": "誘致活動",
        "commandType": "normal",
        "hasCoordinate": False,
        "cost": 1000,
    }
    factory = next(cmd for cmd in body["commands"] if cmd["commandCode"] == "FACTORY")
    assert factory == {
        "commandCode": "FACTORY",
        "name": "工場建設",
        "commandType": "normal",
        "hasCoordinate": True,
        "cost": 100,
    }

    wrong_realm = seeded_client.get("/api/realms/9999/masters")
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"
    assert "details" not in wrong_realm.json()["error"]


def test_put_commands_rejects_extra_fields(seeded_client: TestClient) -> None:
    """name / commandType や未知フィールドを含む入力が 422 で拒否されることを確認する。"""
    payloads = [
        {
            "commands": [
                {
                    "id": "extra-master-fields",
                    "commandCode": "RECRUIT",
                    "name": "誘致活動",
                    "commandType": "normal",
                    "estimatedTurn": 1,
                    "estimatedFundsDelta": -100,
                }
            ]
        },
        {
            "commands": [
                {
                    "id": "unknown-field",
                    "commandCode": "RECRUIT",
                    "unexpectedKey": "nope",
                    "estimatedTurn": 1,
                    "estimatedFundsDelta": -100,
                }
            ]
        },
    ]
    for payload in payloads:
        response = seeded_client.put(
            f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
            json=payload,
        )
        assert response.status_code == 422
        error = response.json()["error"]
        assert error["code"] == "REQUEST_VALIDATION_ERROR"
        assert isinstance(error["details"]["errors"], list)
