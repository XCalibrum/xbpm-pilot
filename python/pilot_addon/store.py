# SPDX-License-Identifier: Apache-2.0
"""Piloty w SQLite w katalogu danych dodatku (przetrwają aktualizację i usunięcie dodatku)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS pilots (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    visibility TEXT NOT NULL DEFAULT 'private',
    name TEXT NOT NULL,
    theme TEXT NOT NULL DEFAULT '',
    layout TEXT NOT NULL,
    created_at TEXT NOT NULL,
    created_by TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    updated_by_id TEXT NOT NULL,
    updated_by TEXT NOT NULL
)
"""


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _pilot(row: sqlite3.Row) -> dict[str, Any]:
    return {**dict(row), "layout": json.loads(row["layout"])}


class Store:
    def __init__(self, folder: Path) -> None:
        self.path = folder / "pilots.db"
        with self._db() as db:
            db.execute(SCHEMA)
            have = {r["name"] for r in db.execute("PRAGMA table_info(pilots)")}
            # udostępnienie agentom: ``agents`` to zgoda właściciela, ``mcp_server_id`` to serwer w zakładce MCP
            if "agents" not in have:
                db.execute(
                    "ALTER TABLE pilots ADD COLUMN agents INTEGER NOT NULL DEFAULT 0"
                )
            if "mcp_server_id" not in have:
                db.execute("ALTER TABLE pilots ADD COLUMN mcp_server_id TEXT")
            # identyfikatory sprzed zdań w adresach (bez myślników) dostają format reszty XBPM
            for row in db.execute(
                "SELECT id FROM pilots WHERE length(id) = 32"
            ).fetchall():
                db.execute(
                    "UPDATE pilots SET id = ? WHERE id = ?",
                    (str(uuid.UUID(row["id"])), row["id"]),
                )

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            with db:  # zatwierdza albo wycofuje
                yield db

    def all(self) -> list[dict[str, Any]]:
        with self._db() as db:
            return [
                _pilot(r) for r in db.execute("SELECT * FROM pilots ORDER BY name, id")
            ]

    def get(self, pilot_id: str) -> dict[str, Any] | None:
        with self._db() as db:
            row = db.execute(
                "SELECT * FROM pilots WHERE id = ?", (pilot_id,)
            ).fetchone()
        return _pilot(row) if row else None

    def ids(self, prefix: str) -> list[str]:
        with self._db() as db:
            rows = db.execute(
                "SELECT id FROM pilots WHERE substr(id, 1, ?) = ? LIMIT 100",
                (len(prefix), prefix),
            )
            return [r["id"] for r in rows]

    def create(self, owner_id: str, owner_name: str, name: str) -> dict[str, Any]:
        pilot_id, now = str(uuid.uuid4()), _now()
        with self._db() as db:
            db.execute(
                "INSERT INTO pilots (id, owner_id, name, layout, created_at, created_by,"
                " updated_at, updated_by_id, updated_by) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    pilot_id,
                    owner_id,
                    name,
                    '{"rows": []}',
                    now,
                    owner_name,
                    now,
                    owner_id,
                    owner_name,
                ),
            )
        pilot = self.get(pilot_id)
        assert pilot is not None
        return pilot

    def save(
        self,
        pilot_id: str,
        name: str,
        layout: dict[str, Any],
        user_id: str,
        user_name: str,
    ) -> None:
        with self._db() as db:
            db.execute(
                "UPDATE pilots SET name = ?, layout = ?, updated_at = ?,"
                " updated_by_id = ?, updated_by = ? WHERE id = ?",
                (
                    name,
                    json.dumps(layout, ensure_ascii=False),
                    _now(),
                    user_id,
                    user_name,
                    pilot_id,
                ),
            )

    def set_agents(self, pilot_id: str, agents: bool, server_id: str | None) -> None:
        with self._db() as db:
            db.execute(
                "UPDATE pilots SET agents = ?, mcp_server_id = ? WHERE id = ?",
                (int(agents), server_id, pilot_id),
            )

    def set_visibility(self, pilot_id: str, visibility: str) -> None:
        with self._db() as db:
            db.execute(
                "UPDATE pilots SET visibility = ? WHERE id = ?", (visibility, pilot_id)
            )

    def delete(self, pilot_id: str) -> None:
        with self._db() as db:
            db.execute("DELETE FROM pilots WHERE id = ?", (pilot_id,))
