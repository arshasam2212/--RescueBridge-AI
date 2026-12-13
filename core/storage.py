"""SQLite persistence. All queries are parameterised; every read is scoped to the client id."""
from __future__ import annotations

import json
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    urgency TEXT NOT NULL,
    incident_type TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_incidents_client ON incidents (client_id, created_at DESC);
"""


def _conn(path: str) -> sqlite3.Connection:
    c = sqlite3.connect(path, timeout=5)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c


def init_db(path: str) -> None:
    with closing(_conn(path)) as c, c:
        c.executescript(SCHEMA)


def save_incident(path: str, client_id: str, result: dict) -> str:
    iid = secrets.token_urlsafe(9)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result = {**result, "id": iid, "created_at": now}
    with closing(_conn(path)) as c, c:
        c.execute(
            "INSERT INTO incidents (id, client_id, created_at, urgency, incident_type, payload) VALUES (?,?,?,?,?,?)",
            (iid, client_id, now, result["final_urgency"], result["incident"]["incident_type"], json.dumps(result, ensure_ascii=False)),
        )
    return iid


def get_incident(path: str, client_id: str, iid: str) -> dict | None:
    with closing(_conn(path)) as c:
        row = c.execute("SELECT payload FROM incidents WHERE id=? AND client_id=?", (iid, client_id)).fetchone()
    return json.loads(row["payload"]) if row else None


def list_incidents(path: str, client_id: str, limit: int = 50) -> list[dict]:
    with closing(_conn(path)) as c:
        rows = c.execute(
            "SELECT id, created_at, urgency, incident_type FROM incidents WHERE client_id=? ORDER BY created_at DESC LIMIT ?",
            (client_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_all(path: str, client_id: str) -> int:
    with closing(_conn(path)) as c, c:
        return c.execute("DELETE FROM incidents WHERE client_id=?", (client_id,)).rowcount
