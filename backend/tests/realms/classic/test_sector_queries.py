from collections.abc import Generator
from contextlib import contextmanager

from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Connection, ExecutionContext
from sqlalchemy.orm import Session

from app.realms.classic.config import CLASSIC_REALM_ID


@contextmanager
def _capture_classic_sector_selects(db: Session) -> Generator[list[str]]:
    """classic_sectors を対象とする SELECT 文を収集する。"""
    engine = db.get_bind()
    statements: list[str] = []

    def _before_cursor_execute(
        _conn: Connection,
        _cursor: object,
        statement: str,
        _parameters: object,
        _context: ExecutionContext | None,
        _executemany: bool,
    ) -> None:
        normalized = " ".join(statement.split())
        if "SELECT" in normalized.upper() and "classic_sectors" in normalized:
            statements.append(normalized)

    event.listen(engine, "before_cursor_execute", _before_cursor_execute)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", _before_cursor_execute)


def test_get_sector_overview_queries_classic_sectors_once_without_terrain_grid(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """GET /sectors/{id} で classic_sectors への SELECT が 1 回のみかつ terrain_grid 非取得。"""
    seeded_db.expunge_all()

    with _capture_classic_sector_selects(seeded_db) as statements:
        response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1")

    assert response.status_code == 200
    assert len(statements) == 1
    assert "terrain_grid" not in statements[0]


def test_put_sector_commands_queries_classic_sectors_once_without_terrain_grid(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """PUT /sectors/{id}/commands で SELECT が 1 回のみかつ terrain_grid 非取得。"""
    seeded_db.expunge_all()

    payload = {
        "commands": [
            {
                "id": "cmd-1",
                "commandCode": "RECRUIT",
                "estimatedTurn": 1,
                "estimatedFundsDelta": -100,
            }
        ]
    }
    with _capture_classic_sector_selects(seeded_db) as statements:
        response = seeded_client.put(
            f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/commands",
            json=payload,
        )

    assert response.status_code == 200
    assert len(statements) == 1
    assert "terrain_grid" not in statements[0]


def test_get_sector_map_loads_sector_and_terrain_grid_once_each(
    seeded_client: TestClient,
    seeded_db: Session,
) -> None:
    """GET /sectors/{id}/map で本体 1 回 + terrain_grid 1 回の計 2 回のみ SELECT されること。"""
    seeded_db.expunge_all()

    with _capture_classic_sector_selects(seeded_db) as statements:
        response = seeded_client.get(f"/api/realms/{CLASSIC_REALM_ID}/sectors/1/map")

    assert response.status_code == 200
    assert len(statements) == 2
    assert "terrain_grid" not in statements[0]
    assert "terrain_grid" in statements[1]
    assert "classic_sectors.terrain_grid" in statements[1]
