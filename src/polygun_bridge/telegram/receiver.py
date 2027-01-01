"""Telethon client factory. No network activity at import time."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..security.access import assert_session_private


@dataclass
class Incoming:
    source_telegram_id: str
    telegram_message_id: int
    body: str


def build_telethon_client(api_id: int, api_hash: str, session_path: str):
    """Import Telethon lazily. Does not connect and does not send a login code."""
    if not api_id or not api_hash or not session_path:
        raise ValueError("missing telegram credentials")
    from telethon import TelegramClient

    # Match Telethon SQLiteSession suffix handling before checking permissions.
    file = str(session_path)
    if not file.endswith(".session"):
        file += ".session"
    assert_session_private(file)
    try:
        Path(file).touch(mode=0o600, exist_ok=False)
    except FileExistsError:
        pass
    assert_session_private(file)
    return TelegramClient(
        file,
        api_id,
        api_hash,
        connection_retries=5,
        retry_delay=5,
        request_retries=0,
        flood_sleep_threshold=0,
    )
