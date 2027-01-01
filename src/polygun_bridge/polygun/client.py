"""PolyGun chat adapter.

A transport only sends a verified callback or a Polymarket URL
and returns the next text messages. It must not invent menu steps.
Live buy/sell is refused in this build: orders stay awaiting_user_confirm.
"""

from __future__ import annotations

from typing import Protocol

from polygun_bridge.parsers.messages import valid_market
from polygun_bridge.polygun.catalog import (
    LiveTradeRefused,
    MenuMismatch,
)

from ..security.inline import authorized, prohibited, sensitive
from .catalog import RULES
from .navigation import select_button


class ReadTransport(Protocol):
    peer_id: int
    buttons: list

    def send_text(self, text: str) -> str: ...
    def click(self, data: bytes) -> str: ...


class PolyGunClient:
    def __init__(self, transport: ReadTransport) -> None:
        self.transport = transport

    def consult(self, action: str) -> str:
        button, validate = select_button(
            self.transport.peer_id, action, self.transport.buttons
        )
        if not authorized(
            "polygun",
            self.transport.peer_id,
            "4",
            "unclassified",
            action,
            button,
            RULES,
        ):
            raise MenuMismatch
        reply = self.transport.click(button.data)
        if validate(reply) is not True:
            raise MenuMismatch
        return reply

    def open_market_url(self, url: str) -> str:
        if not valid_market(url) or sensitive(url) or prohibited(url):
            raise MenuMismatch("refusing non-Polymarket url")
        reply = self.transport.send_text(url)
        if not reply:
            raise MenuMismatch("incomplete PolyGun reply")
        return reply

    def place_order(self, *_args, **_kwargs) -> None:
        raise LiveTradeRefused(
            "live orders are not sent by the bridge; the owner confirms them inside PolyGun"
        )
