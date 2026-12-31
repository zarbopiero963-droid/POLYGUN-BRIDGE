"""PolyGun chat adapter.

A transport only sends an already-documented button label or a Polymarket URL
and returns the next text messages. It must not invent menu steps.
Live buy/sell is refused in this build: orders stay awaiting_user_confirm.
"""

from __future__ import annotations

from typing import Protocol

from polygun_bridge.parsers.messages import valid_market
from polygun_bridge.polygun.catalog import (
    INFO_ACTIONS,
    LiveTradeRefused,
    MenuMismatch,
)


class ReadTransport(Protocol):
    def send_text(self, text: str) -> str: ...
    def click(self, label: str) -> str: ...


class PolyGunClient:
    def __init__(self, transport: ReadTransport) -> None:
        self.transport = transport

    def consult(self, action: str) -> str:
        if action not in INFO_ACTIONS:
            raise MenuMismatch(f"unknown informational action: {action}")
        return self.transport.click(INFO_ACTIONS[action])

    def open_market_url(self, url: str) -> str:
        if not valid_market(url):
            raise MenuMismatch("refusing non-Polymarket url")
        reply = self.transport.send_text(url)
        if not reply:
            raise MenuMismatch("incomplete PolyGun reply")
        return reply

    def place_order(self, *_args, **_kwargs) -> None:
        raise LiveTradeRefused(
            "live orders are not sent by the bridge; the owner confirms them inside PolyGun"
        )
