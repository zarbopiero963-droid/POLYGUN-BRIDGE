"""Library objects and offline transports only. No account or network."""

import asyncio
import json
from datetime import datetime, UTC
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock
import pytest
from telethon.tl.types import Message, PeerUser
from telethon.errors import FloodWaitError
from polygun_bridge.runtime import boot
from polygun_bridge.database.store import Database
from polygun_bridge.polygun.response import extract
from polygun_bridge.polygun.live import Reader
from polygun_bridge.polygun.catalog import MenuMismatch
from polygun_bridge.providers import configured
from polygun_bridge.notifications.delivery import Delivery
from polygun_bridge.cli import main
from scripts.activate import activate

URL = "https://polymarket.com/event/test"


def message(text):
    return Message(
        id=4,
        peer_id=PeerUser(7),
        from_id=PeerUser(7),
        date=datetime.now(UTC),
        message=text,
        out=False,
    )


@pytest.fixture
def router(tmp_path):
    db = Database(tmp_path / "db")
    r = boot(db, 1)
    r.service.resume(1)
    yield r
    db.close()


@pytest.mark.parametrize(
    "action,line,key,value",
    [
        ("balance", "Tradable Balance: $1.1000", "balance", "1.1000"),
        ("portfolio", "Total PnL: -$2.20", "total_pnl", "-2.20"),
        ("orders", "Open Limit Orders: 13 USD", "locked", "13"),
        ("markets", "YES: 33¢", "yes", "0.33"),
        ("markets", "Volume: $1.50", "volume", "1.50"),
    ],
)
def test_telethon_message(action, line, key, value):
    raw = extract(action, message(line), URL)
    assert json.loads(raw)[key] == value


@pytest.mark.parametrize(
    "line",
    [
        "unrelated",
        "Tradable Balance: 12",
        "Tradable Balance: $1,200",
        "Tradable Balance: $1\nTradable Balance: $2",
    ],
)
def test_unknown(line):
    assert extract("balance", message(line)) is None


def test_flood_reopen(router):
    client = MagicMock()
    client.get_messages = AsyncMock(
        side_effect=FloodWaitError(request=None, capture=60)
    )
    for _ in range(2):
        db = Database(router.db.path)
        with pytest.raises(MenuMismatch):
            asyncio.run(
                Reader(client, NS(id=7), boot(db, 1).service).consult(1, "/balance")
            )
        db.close()
    assert client.get_messages.await_count == 1


def test_notifications(router):
    bot = NS(send_message=AsyncMock())
    send = Delivery(bot, 1, router.prefs)
    router.prefs.set_enabled("timeout", False)
    asyncio.run(send("timeout"))
    asyncio.run(send("emergency_stop"))
    bot.send_message.assert_awaited_once_with(1, "emergency_stop", protect_content=True)


def test_edited_dashboard(router):
    client = MagicMock()
    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    buttons = [
        NS(data=b"test", text=t, click=AsyncMock())
        for t in ("Portfolio", "Wallet", "Limit Orders", "Search Markets")
    ]
    anchor = NS(out=False, id=4, raw_text="before", buttons=[buttons], sender_id=7)
    client.get_messages = AsyncMock(return_value=[anchor])

    async def click():
        handler = client.add_event_handler.call_args.args[0]
        await handler(NS(message=message("Tradable Balance: $7.00")))

    buttons[1].click.side_effect = click

    async def pending(*args):
        await asyncio.sleep(10)

    conv = client.conversation.return_value.__aenter__.return_value
    conv.get_response = AsyncMock(side_effect=pending)
    registry = configured(
        client,
        router.service,
        {"POLYGUN_BOT_USERNAME": "synthetic", "POLYGUN_BOT_ID": "7"},
    )

    async def read():
        await registry.connect("polygun")
        assert "7.00" in await registry.consult(1, "/balance")

    asyncio.run(read())
    assert (
        router.db.execute("SELECT state FROM consultations").fetchone()[0] == "received"
    )
    assert "7.00" in router.db.execute("SELECT normalized FROM snapshots").fetchone()[0]
    client.remove_event_handler.assert_called_once()


@pytest.mark.parametrize("failure", ["start", "restart", "none"])
def test_activation(tmp_path, failure):
    old, new = tmp_path / "release.old", tmp_path / "release.new"
    old.mkdir()
    new.mkdir()
    link = tmp_path / "current"
    link.symlink_to(old)
    path = tmp_path / "db"
    db = Database(path)
    db.set_setting("revision", "old")
    db.close()
    key = tmp_path / "key"
    main(["keygen", str(key)])
    calls = []

    def ctl(*args):
        calls.append(args[0])
        if args[0] == "start" and link.resolve() == new and failure == "start":
            raise RuntimeError
        if args[0] == "show":
            if args[2] == "ActiveState":
                return "inactive"
            return (
                "other"
                if failure == "restart" and calls.count("show") > 1
                else "candidate"
            )

    def check():
        db = Database(path)
        db.set_setting("revision", "new")
        db.close()
        (tmp_path / "ready-candidate").touch()

    if failure == "none":
        activate(new, path, key, check, lambda: None, ctl)
    else:
        with pytest.raises(RuntimeError):
            activate(new, path, key, check, lambda: None, ctl)
        assert calls[-1] == "start"
    assert link.resolve() == (new if failure == "none" else old)
    db = Database(path)
    assert db.get_setting("revision") == ("new" if failure == "none" else "old")
    db.close()
