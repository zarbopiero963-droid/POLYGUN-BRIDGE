"""Process state: start, pause, resume, emergency stop. No external order cancellation."""

from __future__ import annotations

from polygun_bridge.database.store import Database
from polygun_bridge.security.access import assert_owner


class BridgeService:
    def __init__(self, db: Database, owner_id: int) -> None:
        self.db = db
        self.owner_id = owner_id

    def start(self, actor_id: int) -> None:
        assert_owner(actor_id, self.owner_id)
        row = self._row()
        if row["emergency_stop"]:
            raise PermissionError("emergency stop is latched; clear it explicitly")
        self.db.execute("UPDATE service_state SET running = 1 WHERE id = 1")
        self.db.commit()

    def pause(self, actor_id: int) -> None:
        assert_owner(actor_id, self.owner_id)
        self.db.execute("UPDATE service_state SET paused = 1 WHERE id = 1")
        self.db.commit()

    def resume(self, actor_id: int) -> None:
        assert_owner(actor_id, self.owner_id)
        if self._row()["emergency_stop"]:
            raise PermissionError("emergency stop is latched")
        self.db.execute("UPDATE service_state SET paused = 0, running = 1 WHERE id = 1")
        self.db.commit()

    def controlled_stop(self, actor_id):
        assert_owner(actor_id, self.owner_id)
        with self.db._conn:
            self.db.execute("UPDATE service_state SET running=0,paused=1 WHERE id=1")
            self.db.execute(
                "UPDATE consultations SET state='suspended' WHERE state='pending'"
            )
            self.db.execute(
                "UPDATE requests SET state='suspended' WHERE state='in_progress'"
            )

    def emergency_stop(self, actor_id: int, reason: str) -> int:
        assert_owner(actor_id, self.owner_id)
        self.db.execute(
            "UPDATE service_state SET running = 0, paused = 1, emergency_stop = 1, emergency_reason = ? WHERE id = 1",
            (reason,),
        )
        self.db.execute(
            "UPDATE consultations SET state='suspended' WHERE state='pending'"
        )
        self.db.execute(
            "UPDATE requests SET state='suspended' WHERE state IN ('queued','in_progress')"
        )
        pending = self.db.execute(
            "SELECT COUNT(*) AS n FROM requests WHERE state IN ('queued', 'suspended', 'uncertain')"
        ).fetchone()["n"]
        self.db.execute(
            "INSERT INTO events(level, code, detail) VALUES ('warning', 'emergency_stop', ?)",
            (f"{reason}; pending={pending}",),
        )
        self.db.commit()
        return int(pending)

    def clear_emergency(self, actor_id: int) -> None:
        assert_owner(actor_id, self.owner_id)
        self.db.execute(
            "UPDATE service_state SET emergency_stop = 0, emergency_reason = NULL, running = 0, paused = 1 WHERE id = 1"
        )
        self.db.commit()

    def status(self) -> dict:
        row = self._row()
        last_message = self.db.execute(
            "SELECT MAX(received_at) AS t FROM messages"
        ).fetchone()["t"]
        last_reply = self.db.execute(
            "SELECT MAX(updated_at) AS t FROM consultations WHERE account=? AND state IN ('received','correlated')",
            (str(self.owner_id),),
        ).fetchone()["t"]
        errors = self.db.execute(
            "SELECT COUNT(*) AS n FROM events WHERE level = 'error'"
        ).fetchone()["n"]
        return {
            "running": bool(row["running"]),
            "paused": bool(row["paused"]),
            "emergency_stop": bool(row["emergency_stop"]),
            "emergency_reason": row["emergency_reason"],
            "version": row["version"],
            "last_message": last_message,
            "last_provider_reply": last_reply,
            "error_count": errors,
        }

    def _row(self):
        return self.db.execute("SELECT * FROM service_state WHERE id = 1").fetchone()
