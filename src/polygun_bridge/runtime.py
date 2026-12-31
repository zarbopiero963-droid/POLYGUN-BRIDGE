"""Long-running entry. Refuses to start without an owner id. Does not log secrets.

Telegram sockets stay down until POLYGUN_ENABLE_NETWORK=1 is set on the VPS
by the owner, after a personal Telethon login performed outside this module.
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
    if not owner.isdigit():
        raise SystemExit("POLYGUN_OWNER_ID is required and must be numeric")
    if os.environ.get("POLYGUN_ENABLE_NETWORK") == "1":
        log.warning("network flag is set; this build still does not place PolyGun orders")
    db = Database(db_path)
    service = BridgeService(db, owner_id=int(owner))
    if not service.status()["emergency_stop"]:
        service.start(int(owner))
    log.info("service loop started version=%s", service.status()["version"])
    try:
        while service.status()["running"] and not service.status()["emergency_stop"]:
            time.sleep(2)
    finally:
        db.close()


if __name__ == "__main__":
    main()
