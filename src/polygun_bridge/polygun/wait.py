import math
import time

from telethon.errors import FloodWaitError

from .catalog import MenuMismatch


def deadline_key(peer_id):
    return f"telegram/flood/{peer_id}"


def wait_until(db, peer_id):
    owner = db.get_setting("telegram_owner")
    deadlines = (deadline_key(peer_id), f"reader_until/polygun/{owner}", "reader_until")
    values = [float(db.get_setting(k, "0")) for k in deadlines]
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("invalid wait deadline")
    return max(values)


def check_wait(db, peer_id):
    if time.time() < wait_until(db, peer_id):
        raise MenuMismatch


def defer(db, peer_id, error: FloodWaitError):
    key = deadline_key(peer_id)
    db.set_setting(
        key, str(max(time.time() + error.seconds, float(db.get_setting(key, "0"))))
    )
