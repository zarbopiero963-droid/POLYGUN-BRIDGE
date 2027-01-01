"""Synthetic boundaries stay in tests and never open sockets."""

from dataclasses import dataclass, field

import pytest

from polygun_bridge.core.service import BridgeService
from polygun_bridge.database.store import Database
from polygun_bridge.polygun.catalog import (
    LiveTradeRefused,
    MenuMismatch,
    require_button,
)
from polygun_bridge.polygun.client import PolyGunClient
from polygun_bridge.queue.intake import Intake
from polygun_bridge.sources.registry import SourceRegistry
from polygun_bridge.telegram.receiver import Incoming
from polygun_bridge.telegram.wiring import drain_into


@dataclass
class FakeTransport:
    """Deterministic stand-in used by tests. Not a connection to PolyGun."""

    peer_id = 7
    buttons: list
    replies: dict[str, str] = field(default_factory=dict)
    sent: list[str] = field(default_factory=list)

    def send_text(self, text: str) -> str:
        self.sent.append(text)
        return self.replies.get(text, "")

    def click(self, data: bytes) -> str:
        label = next(b.text for b in self.buttons if b.data == data)
        require_button(label)
        self.sent.append(label)
        reply = self.replies.get(label)
        if not reply:
            raise MenuMismatch("incomplete PolyGun reply")
        return reply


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


def test_offline_boundary(tmp_path):
    db = Database(tmp_path / "db")
    try:
        sources = SourceRegistry(db)
        sources.add("-1", "private_channel", "test")
        BridgeService(db, 1).resume(1)
        receiver = RecordingReceiver()
        receiver.connect()
        receiver.push(Incoming("-1", 1, "https://polymarket.com/event/test"))
        assert drain_into(receiver, Intake(db, sources))[0]["state"] == "queued"
    finally:
        db.close()


def test_refuse_unsafe_consultation(monkeypatch, reviewed_read):
    from telethon import Button
    from telethon.tl.custom import MessageButton

    from polygun_bridge.polygun import navigation

    button = MessageButton(None, Button.inline("Wallet", b"offline"), None, None, 2)
    transport = FakeTransport([button], {"Wallet": "test"})
    with pytest.raises(MenuMismatch):
        PolyGunClient(transport).consult("balance")
    assert not transport.sent
    monkeypatch.setattr(
        navigation,
        "VERIFIED",
        {(7, "balance", b"offline"): lambda reply: reply == "test"},
    )
    client = PolyGunClient(transport)
    assert client.consult("balance") == "test"
    with pytest.raises(MenuMismatch):
        client.open_market_url("https://polymarket.com.invalid/event/test")
    with pytest.raises(LiveTradeRefused):
        client.place_order()
    assert transport.sent == ["Wallet"]


def test_restart_preserves_pause(tmp_path, monkeypatch):
    from polygun_bridge import runtime

    path = tmp_path / "offline.sqlite"
    db = Database(path)
    BridgeService(db, 1).pause(1)
    db.close()
    monkeypatch.setenv("POLYGUN_DB", str(path))
    monkeypatch.setenv("POLYGUN_OWNER_ID", "1")
    monkeypatch.setenv("POLYGUN_ENABLE_NETWORK", "0")

    def stop_after_boot(_):
        db = Database(path)
        try:
            svc = BridgeService(db, 1)
            assert svc.status()["paused"]
            svc.emergency_stop(1, "test")
        finally:
            db.close()

    monkeypatch.setattr(runtime.time, "sleep", stop_after_boot)
    runtime.main()
    runtime.main()
    db = Database(path)
    try:
        assert BridgeService(db, 1).status()["emergency_stop"]
    finally:
        db.close()
