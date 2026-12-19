from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.sectors.models import ClassicSector


def test_advance_turn_executes_commands_and_persists_map_objects_and_status(
    seeded_client: TestClient,
) -> None:
    """予約保存→開発用ターン進行で地形・同一座標の施設置換・ステータス・残予約が永続化される。"""
    before_period = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/1").json()
    before_turn = before_period["globalTurn"]

    # (5, 4) には初期シードの woods がある。
    # FAST 地ならしで撤去した後、同ターン内の NORMAL 農場整備で同座標へ farm を建設する。
    commands_payload = {
        "commands": [
            {
                "id": "fast-clear-woods",
                "commandCode": "LEVELING_FAST",
                "coordinate": {"x": 5, "y": 4},
                "estimatedTurn": 1,
                "estimatedFundsDelta": -100,
            },
            {
                "id": "build-farm-same-coord",
                "commandCode": "FARM",
                "coordinate": {"x": 5, "y": 4},
                "estimatedTurn": 1,
                "estimatedFundsDelta": -20,
            },
            {
                "id": "next-turn-factory",
                "commandCode": "FACTORY",
                "coordinate": {"x": 6, "y": 5},
                "estimatedTurn": 2,
                "estimatedFundsDelta": -100,
            },
        ]
    }
    put_res = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=commands_payload,
    )
    assert put_res.status_code == 200

    advance_res = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/advance-turn")
    assert advance_res.status_code == 200
    advance_body = advance_res.json()
    assert advance_body["realmId"] == CLASSIC_REALM_ID
    assert advance_body["periodNo"] == 1
    assert advance_body["globalTurn"] == before_turn + 1

    # 開催状態が DB に永続化されている
    after_period = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/1").json()
    assert after_period["globalTurn"] == before_turn + 1

    # 残予約が後続 1 件のみになっている
    overview_res = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1")
    assert overview_res.status_code == 200
    overview = overview_res.json()
    assert [cmd["id"] for cmd in overview["commands"]] == ["next-turn-factory"]
    assert overview["status"]["farm"] == 20000

    # マップ上の (5, 4) が woods から farm(scale=10000) へ置き換わっている
    map_res = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/map")
    assert map_res.status_code == 200
    objects = map_res.json()["objects"]
    replaced_obj = next(obj for obj in objects if obj["coordinate"] == {"x": 5, "y": 4})
    assert replaced_obj["objectType"] == "farm"
    assert replaced_obj["scale"] == 10000


def test_advance_turn_updates_rankings_across_multiple_sectors(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """同一開催に複数セクターがある場合、ターン進行で全セクターの順位が更新・永続化される。"""
    second_sector = ClassicSector(
        sector_id=2,
        period_id=1,
        map_width=4,
        map_height=4,
        is_torus=False,
        terrain_grid=[[{"type": "plains"} for _ in range(4)] for _ in range(4)],
        name="第二の島",
        rank=1,
        population=0,
        funds=1000,
        food=10000,
        area=16,
        farm=0,
        factory=0,
        mine=0,
        unemployed=0,
    )
    seeded_db.add(second_sector)
    seeded_db.commit()

    advance_res = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/advance-turn")
    assert advance_res.status_code == 200

    sector1 = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1").json()
    sector2 = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/2").json()
    assert sector1["status"]["rank"] == 1
    assert sector2["status"]["rank"] == 2


def test_advance_turn_returns_404_for_missing_period_or_wrong_realm(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """存在しない開催番号または別 realm の場合は 404 NOT_FOUND を返すことを確認する。"""
    missing_period = seeded_client.post(
        f"/api/realms/{CLASSIC_REALM_ID}/periods/999/debug/advance-turn"
    )
    assert missing_period.status_code == 404
    assert missing_period.json()["error"]["code"] == "NOT_FOUND"

    # 別 realm 向けの period_no=2 があっても classic realm からは 404
    from app.realms.classic.periods.models import ClassicPeriod

    seeded_db.add(
        ClassicPeriod(
            period_id=99,
            realm_id=9999,
            period_no=2,
            global_turn=1,
            next_turn_at=datetime(2026, 1, 1, 0, 0, tzinfo=UTC),
        )
    )
    seeded_db.commit()

    other_realm_period = seeded_client.post(
        f"/api/realms/{CLASSIC_REALM_ID}/periods/2/debug/advance-turn"
    )
    assert other_realm_period.status_code == 404
    assert other_realm_period.json()["error"]["code"] == "NOT_FOUND"

    wrong_realm = seeded_client.post("/api/realms/9999/periods/1/debug/advance-turn")
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"


def test_debug_reset_resets_turn_to_zero_creates_new_island_and_clears_reservations(
    seeded_client: TestClient,
) -> None:
    """デバッグリセットでターンが0になり、新しい島が生成され予約が消去される。"""
    initial_period = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/1").json()

    # 予約を保存しターンを進めて状態を変更する
    commands_payload = {
        "commands": [
            {
                "id": "fast-clear-woods",
                "commandCode": "LEVELING_FAST",
                "coordinate": {"x": 5, "y": 4},
                "estimatedTurn": 1,
                "estimatedFundsDelta": -100,
            },
            {
                "id": "keep-next-turn",
                "commandCode": "FACTORY",
                "coordinate": {"x": 6, "y": 5},
                "estimatedTurn": 2,
                "estimatedFundsDelta": -100,
            },
        ]
    }
    put_res = seeded_client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json=commands_payload,
    )
    assert put_res.status_code == 200

    advance_res = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/advance-turn")
    assert advance_res.status_code == 200
    assert advance_res.json()["globalTurn"] == initial_period["globalTurn"] + 1

    # リセットを実行する
    before_reset = datetime.now(UTC)
    reset_res = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/reset")
    after_reset = datetime.now(UTC)
    assert reset_res.status_code == 200
    reset_body = reset_res.json()
    assert reset_body["realmId"] == CLASSIC_REALM_ID
    assert reset_body["periodNo"] == 1
    assert reset_body["globalTurn"] == 0

    next_turn_at = datetime.fromisoformat(reset_body["nextTurnAt"].replace("Z", "+00:00"))
    assert before_reset.timestamp() + 5 * 3600 <= next_turn_at.timestamp()
    assert next_turn_at.timestamp() <= after_reset.timestamp() + 7 * 3600

    after_period = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/periods/1").json()
    assert after_period["globalTurn"] == 0

    overview = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1").json()
    assert overview["commands"] == []
    assert overview["status"]["name"] == "Nepthune島"
    assert overview["status"]["rank"] == 1
    assert overview["status"]["funds"] == 100
    assert overview["status"]["food"] == 10000
    assert overview["status"]["population"] == 1000
    assert overview["status"]["farm"] == 0
    assert overview["status"]["factory"] == 0
    assert overview["status"]["mine"] == 0
    assert overview["status"]["unemployed"] == 1000

    after_map = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/map").json()
    terrain_grid = after_map["terrainGrid"]
    land_count = sum(
        1 for row in terrain_grid for cell in row if cell["type"] not in ("sea", "shallow")
    )
    assert overview["status"]["area"] == land_count

    mountain_count = sum(1 for row in terrain_grid for cell in row if cell["type"] == "mountain")
    assert mountain_count == 1

    objects = after_map["objects"]
    assert len(objects) == 6
    woods = [obj for obj in objects if obj["objectType"] == "woods"]
    towns = [obj for obj in objects if obj["objectType"] == "town"]
    assert len(woods) == 4
    assert all(obj["scale"] == 500 for obj in woods)
    assert len(towns) == 2
    assert all(obj["scale"] == 500 for obj in towns)
    for obj in objects:
        coord = obj["coordinate"]
        assert terrain_grid[coord["y"]][coord["x"]]["type"] == "plains"

    # リセット直後に 1 ターン進めてエラーなく Turn 1 に進む
    next_advance_res = seeded_client.post(
        f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/advance-turn"
    )
    assert next_advance_res.status_code == 200
    assert next_advance_res.json()["globalTurn"] == 1


def test_debug_reset_returns_404_for_missing_period_or_wrong_realm(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """デバッグリセットで存在しない開催番号または別 realm の場合は 404 NOT_FOUND を返す。"""
    missing_period = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/999/debug/reset")
    assert missing_period.status_code == 404
    assert missing_period.json()["error"]["code"] == "NOT_FOUND"

    from app.realms.classic.periods.models import ClassicPeriod

    seeded_db.add(
        ClassicPeriod(
            period_id=99,
            realm_id=9999,
            period_no=2,
            global_turn=1,
            next_turn_at=datetime(2026, 1, 1, 0, 0, tzinfo=UTC),
        )
    )
    seeded_db.commit()

    other_realm_period = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/2/debug/reset")
    assert other_realm_period.status_code == 404
    assert other_realm_period.json()["error"]["code"] == "NOT_FOUND"

    wrong_realm = seeded_client.post("/api/realms/9999/periods/1/debug/reset")
    assert wrong_realm.status_code == 404
    assert wrong_realm.json()["error"]["code"] == "NOT_FOUND"
