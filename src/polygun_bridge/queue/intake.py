"""Duplicate protection and request queue. Uncertain items are suspended."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from polygun_bridge.database.store import Database
from polygun_bridge.parsers.messages import parse_message
from polygun_bridge.sources.registry import SourceRegistry

from ..security.inline import prohibited, sensitive


class Intake:
    def __init__(self, db: Database, sources: SourceRegistry) -> None:
        self.db = db
        self.sources = sources

    def accept(self, **kwargs):
        with self.db._conn:
            self.db.execute("BEGIN IMMEDIATE")
            return self._accept(**kwargs)

    def _accept(
        self,
        *,
        source_telegram_id: str,
        telegram_message_id: int,
        body: str,
        received_at: datetime | None = None,
    ) -> dict:
        received_at = received_at or datetime.now(UTC)
        if not self.sources.is_authorized(source_telegram_id):
            self._event("warning", "unauthorized_source", source_telegram_id)
            return {"state": "rejected", "reason": "unauthorized_source"}
        stopped = self.db.execute(
            "SELECT running, emergency_stop, paused FROM service_state WHERE id = 1"
        ).fetchone()
        if not stopped["running"] or stopped["emergency_stop"] or stopped["paused"]:
            return {"state": "rejected", "reason": "service_not_accepting"}
        if sensitive(body) or prohibited(body):
            return {"state": "rejected", "reason": "restricted_content"}
        content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        existing = self.db.execute(
            "SELECT state FROM duplicates WHERE source_telegram_id = ? AND (telegram_message_id = ? OR content_hash = ?)",
            (str(source_telegram_id), telegram_message_id, content_hash),
        ).fetchone()
        if existing is not None:
            self._event(
                "info", "duplicate", f"{source_telegram_id}:{telegram_message_id}"
            )
            return {"state": "duplicate", "reason": existing["state"]}
        source = self.sources.get(source_telegram_id)
        parsed = parse_message(body, fmt=source["message_format"])
        if not 0 <= (datetime.now(UTC) - received_at).total_seconds() <= 3600:
            parsed.status, parsed.reason = "uncertain", "stale"
        self.db.execute(
            "INSERT INTO duplicates(source_telegram_id, telegram_message_id, content_hash, state) VALUES (?, ?, ?, ?)",
            (str(source_telegram_id), telegram_message_id, content_hash, parsed.status),
        )
        cur = self.db.execute(
            "INSERT INTO messages(source_id, telegram_message_id, content_hash, body, received_at) VALUES (?, ?, ?, ?, ?)",
            (
                source["id"],
                telegram_message_id,
                content_hash,
                body,
                received_at.isoformat(),
            ),
        )
        message_id = int(cur.lastrowid)
        self.db.execute(
            "INSERT INTO extracted(message_id, status, payload_json, reason) VALUES (?, ?, ?, ?)",
            (
                message_id,
                parsed.status,
                json.dumps(parsed.fields, ensure_ascii=False, sort_keys=True),
                parsed.reason,
            ),
        )
        state = {"accepted": "queued", "uncertain": "suspended"}.get(
            parsed.status, "rejected"
        )
        req = self.db.execute(
            "INSERT INTO requests(message_id, state, reason) VALUES (?, ?, ?)",
            (message_id, state, parsed.reason),
        )
        self._event("info", f"message_{state}", parsed.reason)
        return {
            "state": state,
            "reason": parsed.reason,
            "request_id": int(req.lastrowid),
            "fields": parsed.fields,
        }

    def _event(self, level: str, code: str, detail: str) -> None:
        self.db.execute(
            "INSERT INTO events(level, code, detail) VALUES (?, ?, ?)",
            (level, code, detail),
        )
