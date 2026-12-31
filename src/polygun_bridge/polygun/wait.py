import time
from telethon.errors import FloodWaitError
from .catalog import MenuMismatch


def deadline_key(peer_id):
    return f"telegram/flood/{peer_id}"


def check_wait(db, peer_id):
    if time.time() < float(db.get_setting(deadline_key(peer_id), "0")):
        raise MenuMismatch


def defer(db, peer_id, error: FloodWaitError):
    key = deadline_key(peer_id)
    db.set_setting(
        key, str(max(time.time() + error.seconds, float(db.get_setting(key, "0"))))
    )
