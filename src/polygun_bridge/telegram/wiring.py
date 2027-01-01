"""Connect an offline receiver to intake. No socket is opened."""

from __future__ import annotations

import os
from typing import Protocol

from polygun_bridge.queue.intake import Intake
from polygun_bridge.security.access import assert_session_private
from polygun_bridge.telegram.receiver import Incoming

__all__ = ["Receiver", "assert_session_private", "drain_into", "network_allowed"]


class Receiver(Protocol):
    connected: bool

    def drain(self) -> list[Incoming]: ...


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
