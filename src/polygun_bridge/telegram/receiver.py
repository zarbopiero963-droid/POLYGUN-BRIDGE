"""Telethon boundary.

The real client is constructed only when explicitly enabled and credentials
exist outside the repository. Tests use RecordingReceiver, which never dials.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Incoming:
    source_telegram_id: str
    telegram_message_id: int
    body: str


class RecordingReceiver:
    """Offline stand-in for the Telethon update loop."""

    def __init__(self) -> None:
        self.connected = False
        self.items: list[Incoming] = []

    def connect(self) -> None:
        self.connected = True

    def disconnect(self) -> None:
        self.connected = False

    def push(self, item: Incoming) -> None:
        if not self.connected:
            raise RuntimeError("disconnected")
        self.items.append(item)

    def drain(self) -> list[Incoming]:
        batch, self.items = self.items, []
        return batch


def build_telethon_client(api_id: int, api_hash: str, session_path: str):
    """Import Telethon lazily. Does not connect and does not send a login code."""
    if not api_id or not api_hash or not session_path:
        raise ValueError("missing telegram credentials")
    from telethon import TelegramClient

    return TelegramClient(
        session_path,
        api_id,
        api_hash,
        connection_retries=5,
        retry_delay=5,
        request_retries=0,
        flood_sleep_threshold=0,
    )
