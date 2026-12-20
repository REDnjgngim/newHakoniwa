from fastapi.testclient import TestClient

from app.realms.classic.config import CLASSIC_REALM_ID


def _advance_turn(client: TestClient) -> int:
    res = client.post(f"/api/realms/{CLASSIC_REALM_ID}/periods/1/debug/advance-turn")
    assert res.status_code == 200
    return int(res.json()["globalTurn"])


def _queue_leveling_and_farm(client: TestClient) -> None:
    # (5, 4) の森を撤去しつつ複数ターン分のコマンドを予約して command_execute を発生させる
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

    # 1. デフォルト: 最新 1 ターン分を途中分割せず seq 降順で返却
    latest_res = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs")
    assert latest_res.status_code == 200
    latest = latest_res.json()
    assert latest["sectorId"] == 1
    assert latest["hasMore"] is True
    assert latest["nextBeforeTurn"] == t3
    assert latest["logs"]
    assert {item["globalTurn"] for item in latest["logs"]} == {t3}
    latest_seqs = [item["seq"] for item in latest["logs"]]
    assert latest_seqs == sorted(latest_seqs, reverse=True)
    assert latest_seqs[-1] == 1
    latest_ids = [item["id"] for item in latest["logs"]]
    assert all(isinstance(log_id, int) and log_id >= 1 for log_id in latest_ids)
    assert latest_ids == sorted(latest_ids, reverse=True)
    assert len(set(latest_ids)) == len(latest_ids)
    latest_action_ids = [item["actionId"] for item in latest["logs"]]
    assert all(
        isinstance(action_id, int) and not isinstance(action_id, bool) and action_id >= 1
        for action_id in latest_action_ids
    )

    # 2. beforeTurn + turnLimit=2 で過去ターンを globalTurn DESC, seq DESC で遡る
    older_res = seeded_client.get(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs",
        params={"beforeTurn": t3, "turnLimit": 2},
    )
    assert older_res.status_code == 200
    older = older_res.json()
    assert older["hasMore"] is False
    assert "nextBeforeTurn" not in older
    order_keys = [(item["globalTurn"], item["seq"]) for item in older["logs"]]
    expected_keys = sorted(order_keys, key=lambda pair: (-pair[0], -pair[1]))
    assert order_keys == expected_keys
    assert {item["globalTurn"] for item in older["logs"]} == {t2, t1}

    # 3. globalTurn 明示指定（seq 降順）
    single_res = seeded_client.get(
        f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/logs",
        params={"globalTurn": t2},
    )
    assert single_res.status_code == 200
    single = single_res.json()
    assert {item["globalTurn"] for item in single["logs"]} == {t2}
    single_seqs = [item["seq"] for item in single["logs"]]
    assert single_seqs == sorted(single_seqs, reverse=True)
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
            ("eventType", "command_execute"),
            ("eventType", "terrain_change"),
            ("eventType", "object_change"),
            ("eventType", "resource_change"),
        ],
    )
    assert filter_res.status_code == 200
    filtered = filter_res.json()["logs"]
    assert filtered
    filtered_types = {item["type"] for item in filtered}
    assert filtered_types <= {
        "command_execute",
        "terrain_change",
        "object_change",
        "resource_change",
    }
    assert {"command_execute", "object_change"} <= filtered_types
    # 同一 action_id に command_execute と object_change が束ねられている
    leveling_cmd = next(
        item
        for item in filtered
        if item["type"] == "command_execute" and item["metadata"]["command_code"] == "LEVELING_FAST"
    )
    same_action_types = {
        item["type"] for item in filtered if item["actionId"] == leveling_cmd["actionId"]
    }
    assert {"command_execute", "object_change"} <= same_action_types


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
