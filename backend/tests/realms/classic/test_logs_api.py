from fastapi.testclient import TestClient

from app.realms.classic.config import CLASSIC_REALM_ID


def _advance_turn(client: TestClient) -> int:
    res = client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/advance-turn")
    assert res.status_code == 200
    return int(res.json()["globalTurn"])


def _queue_leveling_and_farm(client: TestClient) -> None:
    # (5, 4) の森を撤去しつつ複数ターン分のコマンドを予約して command_executed を発生させる
    put_res = client.put(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
        json={
            "commands": [
                {
                    "id": "cmd-turn-a",
                    "commandCode": "LEVELING_FAST",
                    "coordinate": {"x": 5, "y": 4},
                    "estimatedTurn": 1,
                    "estimatedFundsDelta": -100,
                },
                {
                    "id": "cmd-turn-b",
                    "commandCode": "FARM",
                    "coordinate": {"x": 5, "y": 4},
                    "estimatedTurn": 1,
                    "estimatedFundsDelta": -20,
                },
                {
                    "id": "cmd-turn-c",
                    "commandCode": "RECRUIT",
                    "estimatedTurn": 2,
                    "estimatedFundsDelta": -10,
                },
            ]
        },
    )
    assert put_res.status_code == 200


def test_logs_api_turn_paging_explicit_turn_incremental_and_filter(
    seeded_client: TestClient,
) -> None:
    """ターン進行後のログを最新取得・過去遡り・ターン指定・増分・種別フィルタで検証する。"""
    _queue_leveling_and_farm(seeded_client)
    t1 = _advance_turn(seeded_client)
    t2 = _advance_turn(seeded_client)
    t3 = _advance_turn(seeded_client)

    # 1. デフォルト: 最新 1 ターン分を途中分割せず seq 昇順で返却
    latest_res = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs")
    assert latest_res.status_code == 200
    latest = latest_res.json()
    assert latest["sectorId"] == 1
    assert latest["hasMore"] is True
    assert latest["nextBeforeTurn"] == t3
    assert latest["logs"]
    assert {item["globalTurn"] for item in latest["logs"]} == {t3}
    latest_seqs = [item["seq"] for item in latest["logs"]]
    assert latest_seqs == sorted(latest_seqs)
    assert latest_seqs[0] == 1

    # 2. beforeTurn + turnLimit=2 で過去ターンを globalTurn DESC, seq ASC で遡る
    older_res = seeded_client.get(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs",
        params={"beforeTurn": t3, "turnLimit": 2},
    )
    assert older_res.status_code == 200
    older = older_res.json()
    assert older["hasMore"] is False
    assert "nextBeforeTurn" not in older
    order_keys = [(item["globalTurn"], item["seq"]) for item in older["logs"]]
    expected_keys = sorted(order_keys, key=lambda pair: (-pair[0], pair[1]))
    assert order_keys == expected_keys
    assert {item["globalTurn"] for item in older["logs"]} == {t2, t1}

    # 3. globalTurn 明示指定
    single_res = seeded_client.get(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs",
        params={"globalTurn": t2},
    )
    assert single_res.status_code == 200
    single = single_res.json()
    assert {item["globalTurn"] for item in single["logs"]} == {t2}
    assert single["hasMore"] is True
    assert single["nextBeforeTurn"] == t2

    # 4. afterTurn + afterSeq 増分取得は (globalTurn, seq) 昇順
    pivot_seq = 1
    inc_res = seeded_client.get(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs",
        params={"afterTurn": t1, "afterSeq": pivot_seq},
    )
    assert inc_res.status_code == 200
    inc = inc_res.json()
    assert inc["hasMore"] is False
    assert "nextBeforeTurn" not in inc
    inc_keys = [(item["globalTurn"], item["seq"]) for item in inc["logs"]]
    assert inc_keys
    assert inc_keys == sorted(inc_keys)
    assert all(key > (t1, pivot_seq) for key in inc_keys)

    # 5. eventType 複数指定フィルタ
    filter_res = seeded_client.get(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs",
        params=[
            ("beforeTurn", str(t3 + 1)),
            ("turnLimit", "5"),
            ("eventType", "command_executed"),
            ("eventType", "resource_change"),
        ],
    )
    assert filter_res.status_code == 200
    filtered = filter_res.json()["logs"]
    assert filtered
    assert {item["type"] for item in filtered} <= {"command_executed", "resource_change"}
    assert "command_executed" in {item["type"] for item in filtered}


def test_logs_api_validation_errors_and_not_found(seeded_client: TestClient) -> None:
    """不正なクエリ組み合わせで 422、存在しないセクターで 404 を返す。"""
    base_url = f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs"

    invalid_queries: list[dict[str, str]] = [
        {"afterTurn": "1"},
        {"afterSeq": "1"},
        {"afterTurn": "1", "afterSeq": "1", "beforeTurn": "2"},
        {"afterTurn": "1", "afterSeq": "1", "globalTurn": "1"},
        {"globalTurn": "1", "beforeTurn": "2"},
    ]
    for params in invalid_queries:
        res = seeded_client.get(base_url, params=params)
        assert res.status_code == 422
        assert res.json()["error"]["code"] == "INVALID_LOG_QUERY"

    not_found = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/999/logs")
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "NOT_FOUND"


def test_logs_api_returns_empty_after_debug_reset(seeded_client: TestClient) -> None:
    """デバッグリセット後は旧セクターのログが削除され 0 件になる。"""
    _queue_leveling_and_farm(seeded_client)
    _advance_turn(seeded_client)

    before_reset = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs")
    assert before_reset.status_code == 200
    assert len(before_reset.json()["logs"]) > 0

    reset_res = seeded_client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/reset")
    assert reset_res.status_code == 200

    after_reset = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs")
    assert after_reset.status_code == 200
    body = after_reset.json()
    assert body["logs"] == []
    assert body["hasMore"] is False
    assert "nextBeforeTurn" not in body
