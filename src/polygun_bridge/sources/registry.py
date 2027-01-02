"""Authorized Telegram sources. Unknown sources are never processed."""

from __future__ import annotations

from polygun_bridge.database.store import Database

ALLOWED_KINDS = {
    "public_group",
    "private_group",
    "public_channel",
    "private_channel",
    "bot",
    "private_chat",
    "saved_messages",
}


class SourceError(ValueError):
    pass


class SourceRegistry:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add(
        self,
        telegram_id: str,
        kind: str,
        name: str,
        message_format: str = "auto",
        *,
        enabled: bool = True,
    ) -> int:
        if kind not in ALLOWED_KINDS:
            raise SourceError(f"unsupported source kind: {kind}")
        if not str(telegram_id).strip():
            raise SourceError("telegram id required")
        cur = self.db.execute(
            "INSERT INTO sources(telegram_id, kind, name, message_format, enabled) VALUES (?, ?, ?, ?, ?)",
            (str(telegram_id), kind, name, message_format, int(enabled)),
        )
        self.db.commit()
        return int(cur.lastrowid)

    def rename(self, telegram_id: str, name: str) -> None:
        self._require(telegram_id)
        self.db.execute(
            "UPDATE sources SET name = ? WHERE telegram_id = ?",
            (name, str(telegram_id)),
        )
        self.db.commit()

    def set_format(self, telegram_id: str, message_format: str) -> None:
        self._require(telegram_id)
        self.db.execute(
            "UPDATE sources SET message_format = ? WHERE telegram_id = ?",
            (message_format, str(telegram_id)),
        )
        self.db.commit()

    def set_enabled(self, telegram_id: str, enabled: bool) -> None:
        if (
            enabled
            and self.get(telegram_id)
            and self.db.get_setting(f"removed/{self.get(telegram_id)['id']}")
        ):
            raise SourceError("removed source")
        self._require(telegram_id)
        self.db.execute(
            "UPDATE sources SET enabled = ? WHERE telegram_id = ?",
            (1 if enabled else 0, str(telegram_id)),
        )
        self.db.commit()

    def remove(self, telegram_id: str) -> None:
        self._require(telegram_id)
        self.db.execute(
            "UPDATE sources SET enabled=0 WHERE telegram_id = ?", (str(telegram_id),)
        )
        self.db.commit()

    def get(self, telegram_id: str):
        return self.db.execute(
            "SELECT * FROM sources WHERE telegram_id = ?", (str(telegram_id),)
        ).fetchone()

    def is_authorized(self, telegram_id: str) -> bool:
        row = self.get(telegram_id)
        return row is not None and bool(row["enabled"])

    def list_all(self):
        return self.db.execute("SELECT * FROM sources ORDER BY id").fetchall()

    def _require(self, telegram_id: str) -> None:
        if self.get(telegram_id) is None:
            raise SourceError("unknown source")
