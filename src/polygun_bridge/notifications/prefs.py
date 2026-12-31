"""Per-event notification switches. Default is enabled, individually mutable."""

from __future__ import annotations

from polygun_bridge.database.store import Database

EVENTS = (
    "service_start",
    "service_stop",
    "restart",
    "source_added",
    "message_received",
    "message_parsed",
    "message_rejected",
    "duplicate",
    "market_unknown",
    "polygun_reply",
    "timeout",
    "telegram_disconnect",
    "telegram_reconnect",
    "auth_error",
    "provider_offline",
    "provider_recovered",
    "flood_wait",
    "keyboard_changed",
    "menu_ambiguous",
    "database_error",
    "vps_resources",
    "update_available",
    "emergency_stop",
)


class NotificationPrefs:
    def __init__(self, db: Database) -> None:
        self.db = db
        for key in EVENTS:
            self.db.execute(
                "INSERT OR IGNORE INTO notifications(event_key, enabled) VALUES (?, 1)",
                (key,),
            )
        self.db.commit()

    def set_enabled(self, event_key: str, enabled: bool) -> None:
        if event_key not in EVENTS:
            raise KeyError(event_key)
        self.db.execute(
            "UPDATE notifications SET enabled = ? WHERE event_key = ?",
            (1 if enabled else 0, event_key),
        )
        self.db.commit()

    def enabled(self, event_key: str) -> bool:
        row = self.db.execute(
            "SELECT enabled FROM notifications WHERE event_key = ?", (event_key,)
        ).fetchone()
        return bool(row and row["enabled"])
