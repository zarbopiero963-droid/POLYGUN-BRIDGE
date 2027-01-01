"""SQLite persistence: migrations, integrity, backup, restore."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from polygun_bridge import __version__

from .v3 import SQL as V3
from .v4 import SQL as V4
from .v5 import SQL as V5
from .v5 import retire_unkeyed

SCHEMA_VERSION = 5


def migrate_providers(connection, version, target=SCHEMA_VERSION):
    if version < 3 <= target:
        connection.executescript(V3)
    if version < 4 <= target:
        connection.executescript(V4)
    if version < 5 <= target:
        connection.executescript(V5)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS settings_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    message_format TEXT NOT NULL DEFAULT 'auto',
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id INTEGER NOT NULL,
    telegram_message_id INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    body TEXT NOT NULL,
    received_at TEXT NOT NULL,
    UNIQUE(source_id, telegram_message_id),
    FOREIGN KEY(source_id) REFERENCES sources(id)
);
CREATE TABLE IF NOT EXISTS extracted (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    reason TEXT,
    FOREIGN KEY(message_id) REFERENCES messages(id)
);
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER,
    state TEXT NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    FOREIGN KEY(message_id) REFERENCES messages(id)
);
CREATE TABLE IF NOT EXISTS polygun_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER,
    kind TEXT NOT NULL,
    body TEXT NOT NULL,
    received_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS markets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT,
    raw_text TEXT NOT NULL,
    consulted_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS duplicates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_telegram_id TEXT NOT NULL,
    telegram_message_id INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    state TEXT NOT NULL,
    UNIQUE(source_telegram_id, telegram_message_id, content_hash)
);
CREATE TABLE IF NOT EXISTS notifications (
    event_key TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT NOT NULL,
    code TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS service_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    running INTEGER NOT NULL DEFAULT 0,
    paused INTEGER NOT NULL DEFAULT 0,
    emergency_stop INTEGER NOT NULL DEFAULT 0,
    emergency_reason TEXT,
    version TEXT NOT NULL
);
"""


_V2_INDEXES = (
    "CREATE INDEX IF NOT EXISTS duplicate_content ON duplicates(source_telegram_id,content_hash)",
    "CREATE INDEX IF NOT EXISTS pending_requests ON requests(state)",
)


def create_schema_reference(
    connection: sqlite3.Connection, version=SCHEMA_VERSION
) -> None:
    """Build the expected schema on a fresh in-memory connection, never the source."""
    connection.executescript(_SCHEMA)
    for statement in _V2_INDEXES:
        connection.execute(statement)
    migrate_providers(connection, 2, version)


class Database:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        if self.path.is_symlink() or (self.path.exists() and not self.path.is_file()):
            raise PermissionError("unsafe database path")
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        os.chmod(self.path, 0o600)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        try:
            self.migrate()
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        self._conn.close()

    def migrate(self) -> None:
        if self.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
        ).fetchone():
            version = self.execute(
                "SELECT max(version) FROM schema_migrations"
            ).fetchone()[0]
            if version not in (1, 2, 3, 4, SCHEMA_VERSION):
                raise RuntimeError("unsupported schema")
            if (
                version == 4
                and not self.execute(
                    "SELECT 1 FROM pragma_table_info('consultations') WHERE name='retry_of'"
                ).fetchone()
            ):
                raise RuntimeError("incompatible v4 schema")
        self._conn.executescript(_SCHEMA)
        row = self._conn.execute(
            "SELECT MAX(version) AS v FROM schema_migrations"
        ).fetchone()
        if row["v"] not in (None, 1, 2, 3, 4, SCHEMA_VERSION):
            raise RuntimeError("unsupported schema")
        if row["v"] is None:
            self._conn.execute(
                "INSERT INTO schema_migrations(version) VALUES (?)", (1,)
            )
            self._conn.execute(
                "INSERT INTO service_state(id, running, paused, emergency_stop, version) VALUES (1, 0, 0, 0, ?)",
                (__version__,),
            )
            self._conn.commit()

        if row["v"] in (None, 1):
            with self._conn:
                for statement in _V2_INDEXES:
                    self.execute(statement)
                self.execute(
                    "INSERT INTO schema_migrations(version) VALUES (?)",
                    (2,),
                )
        migrate_providers(self._conn, row["v"] or 2)
        retire_unkeyed(self._conn)
        self.execute(
            "UPDATE service_state SET version=? WHERE id=1 AND version<>?",
            (__version__, __version__),
        )
        self.commit()

    def integrity_ok(self) -> bool:
        row = self._conn.execute("PRAGMA integrity_check").fetchone()
        return row[0] == "ok"

    def set_setting(self, key: str, value: str) -> None:
        old = self._conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        self._conn.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')",
            (key, value),
        )
        self._conn.execute(
            "INSERT INTO settings_history(key, old_value, new_value) VALUES (?, ?, ?)",
            (key, None if old is None else old["value"], value),
        )
        self._conn.commit()

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self._conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return default if row is None else row["value"]

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def commit(self) -> None:
        self._conn.commit()
