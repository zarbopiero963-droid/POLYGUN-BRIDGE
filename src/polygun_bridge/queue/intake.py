"""Duplicate protection and request queue. Uncertain items are suspended."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from decimal import Decimal

from polygun_bridge.database.store import Database
from polygun_bridge.sources.registry import SourceRegistry

from ..parsers.messages import LINK
from ..parsers.signals import parse
from ..security.inline import prohibited, sensitive
from ..sources.profiles import profile, resolve


def restricted(body):
    # Also ignore long, benign localized slugs for the base64 heuristic.
    filtered = re.sub(
        LINK, lambda m: m[0] if re.search(r"[a-fA-F0-9]{32,}", m[0]) else " ", body
    )
    return (
        sensitive(filtered)
        or prohibited(body)
        or re.search(
            r"(?i)\b(?:password|otp|passcode|secret|token|api_hash)\b|[a-fA-F0-9]{32,}",
            body,
        )
    )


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
        source = self.sources.get(source_telegram_id)
        scope = (str(source_telegram_id), telegram_message_id)
        content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        existing = self.db.execute(
            "SELECT content_hash,state FROM duplicates WHERE source_telegram_id=? AND telegram_message_id=? ORDER BY id LIMIT 1",
            scope,
        ).fetchone()
        if existing:
            if existing[0] != content_hash:
                self._invalidate(source["id"], telegram_message_id)
            return {"state": "duplicate", "reason": existing["state"]}
        stopped = self.db.execute(
            "SELECT running, emergency_stop, paused FROM service_state WHERE id = 1"
        ).fetchone()
        if not stopped["running"] or stopped["emergency_stop"] or stopped["paused"]:
            return {"state": "rejected", "reason": "service_not_accepting"}
        if restricted(body):
            self._event("warning", "message_rejected", "restricted_content")
            return {"state": "rejected", "reason": "restricted_content"}
        fmt, config = resolve(self.db, profile(self.db, source))
        parsed = parse(body, fmt, config, received_at)
        if config.provider and parsed.fields:
            parsed.fields["binding"] = [config.provider, config.account]
        hashes = [content_hash]
        if "selection" in parsed.fields:
            data = parsed.fields.copy()
            del data["expires"]
            for key in (
                "amount",
                "line",
                "price",
                "max_price",
                "decimal_odds",
                "american_odds",
            ):
                if key in data:
                    data[key] = str(Decimal(data[key]).normalize() or 0)
            hashes.append(
                "signal/"
                + hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
            )
        if any(
            self.db.execute(
                "SELECT 1 FROM duplicates WHERE source_telegram_id=? AND content_hash=?",
                (scope[0], digest),
            ).fetchone()
            for digest in (hashes if config.dedup == "semantic" else hashes[:1])
        ):
            self.db.execute(
                "INSERT INTO duplicates(source_telegram_id,telegram_message_id,content_hash,state) VALUES(?,?,?,'duplicate')",
                (*scope, content_hash),
            )
            self._event("info", "duplicate", "content")
            return {"state": "duplicate", "reason": "content"}
        for digest in hashes:
            self.db.execute(
                "INSERT INTO duplicates(source_telegram_id,telegram_message_id,content_hash,state) VALUES(?,?,?,?)",
                (*scope, digest, parsed.status),
            )
        cur = self.db.execute(
            "INSERT INTO messages(source_id, telegram_message_id, content_hash, body, received_at) VALUES (?, ?, ?, ?, ?)",
            (
                source["id"],
                telegram_message_id,
                content_hash,
                body if parsed.fields else "",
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

    def _invalidate(self, source_id, mid):
        self.db.execute(
            """UPDATE requests SET state='suspended',reason='edited'
            WHERE message_id IN (SELECT id FROM messages WHERE source_id=? AND telegram_message_id=?)
            AND state IN ('queued','in_progress','suspended')""",
            (source_id, mid),
        )
        self._event("warning", "message_suspended", "edited")

    def edited(self, chat, mid):
        # Even edits during pause, or arriving before the original, invalidate the ID.
        with self.db._conn:
            self.db.execute("BEGIN IMMEDIATE")
            source = self.sources.get(chat)
            if source:
                self._invalidate(source["id"], mid)
                self.db.execute(
                    "INSERT OR IGNORE INTO duplicates(source_telegram_id,telegram_message_id,content_hash,state) VALUES(?,?,'edited','suspended')",
                    (chat, mid),
                )

    def _event(self, level: str, code: str, detail: str) -> None:
        self.db.execute(
            "INSERT INTO events(level, code, detail) VALUES (?, ?, ?)",
            (level, code, detail),
        )
