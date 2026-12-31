"""Connect an offline receiver to intake. No socket is opened."""

from __future__ import annotations

import os
from pathlib import Path

from polygun_bridge.queue.intake import Intake
from typing import Protocol
from polygun_bridge.telegram.receiver import Incoming


class Receiver(Protocol):
    connected: bool

    def drain(self) -> list[Incoming]: ...


def assert_session_private(path: str) -> None:
    file = Path(path)
    if file.is_symlink() or (file.exists() and not file.is_file()):
        raise PermissionError("invalid session path")
    if not file.exists():
        return
    mode = file.stat().st_mode & 0o077
    if mode != 0:
        raise PermissionError("session file is readable by group or others")


def drain_into(receiver: Receiver, intake: Intake) -> list[dict]:
    if not receiver.connected:
        raise RuntimeError("receiver disconnected")
    results = []
    for item in receiver.drain():
        results.append(
            intake.accept(
                source_telegram_id=item.source_telegram_id,
                telegram_message_id=item.telegram_message_id,
                body=item.body,
            )
        )
    return results


def network_allowed() -> bool:
    return os.environ.get("POLYGUN_ENABLE_NETWORK") == "1"
