"""Long-running entry. Refuses to start without an owner id. Does not log secrets.

This baseline has no network event loop. Fail closed if network mode is requested.
"""

from __future__ import annotations

import os
import time

from polygun_bridge.core.logging_setup import configure_logging
from polygun_bridge.core.service import BridgeService
from polygun_bridge.database.store import Database


def main() -> None:
    log = configure_logging()
    owner = os.environ.get("POLYGUN_OWNER_ID", "").strip()
    db_path = os.environ.get("POLYGUN_DB", "/var/lib/polygun-bridge/bridge.sqlite")
    if not owner.isascii() or not owner.isdigit() or int(owner) <= 0:
        raise SystemExit("POLYGUN_OWNER_ID is required and must be numeric")
    if os.environ.get("POLYGUN_ENABLE_NETWORK") == "1":
        raise SystemExit("Network mode unavailable in this offline build")
    db = Database(db_path)
    service = BridgeService(db, owner_id=int(owner))
    try:
        db.execute(
            "UPDATE requests SET state='suspended' WHERE state IN ('uncertain','in_progress')"
        )
        db.commit()
        if not service.status()["emergency_stop"]:
            service.start(int(owner))
        log.info("offline_loop_started")
        while service.status()["running"] and not service.status()["emergency_stop"]:
            time.sleep(2)
    finally:
        db.close()


if __name__ == "__main__":
    main()
