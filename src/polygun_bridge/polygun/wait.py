import time

from telethon.errors import FloodWaitError

from .catalog import MenuMismatch


def deadline_key(peer_id):
    return f"telegram/flood/{peer_id}"


def check_wait(db, peer_id):
    owner = db.get_setting("telegram_owner")
    deadlines = (deadline_key(peer_id), f"reader_until/polygun/{owner}", "reader_until")
    if time.time() < max(float(db.get_setting(k, "0")) for k in deadlines):
        raise MenuMismatch


def defer(db, peer_id, error: FloodWaitError):
    key = deadline_key(peer_id)
    db.set_setting(
        key, str(max(time.time() + error.seconds, float(db.get_setting(key, "0"))))
    )
