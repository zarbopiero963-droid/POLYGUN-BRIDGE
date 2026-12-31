"""Library objects and offline transports only. No account or network."""

import asyncio
import json
from datetime import UTC, datetime
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock

import pytest
from telethon.errors import FloodWaitError
from telethon.tl.types import Message, PeerUser

from polygun_bridge.cli import main
from polygun_bridge.database.store import Database
from polygun_bridge.notifications.delivery import Delivery
from polygun_bridge.polygun.catalog import MenuMismatch
from polygun_bridge.polygun.live import Reader
from polygun_bridge.polygun.response import extract
from polygun_bridge.providers import configured
from polygun_bridge.runtime import boot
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


def test_edited_dashboard(router, reviewed_fixture):
    client = MagicMock()
    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    buttons = [
        NS(data=b"test", text=t, click=AsyncMock())
        for t in ("Portfolio", "Wallet", "Limit Orders", "Search Markets")
    ]
    anchor = NS(
        out=False,
        id=4,
        raw_text="before",
        chat_id=7,
        fwd_from=None,
        via_bot_id=None,
        reply_to_msg_id=None,
        edit_date=None,
        date=datetime.now(UTC),
        buttons=[buttons],
        sender_id=7,
    )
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


def test_market_list():
    raw = extract("markets", message(URL + " https://example.org/ignore"))
    assert json.loads(raw)["urls"] == [URL]
    assert extract("markets", message(URL + "\nYES: 33¢"), URL + "-other") is None


def test_direct_reply_rejected(router):
    client = MagicMock()
    conv = client.conversation.return_value.__aenter__.return_value
    client.get_messages = AsyncMock(return_value=[])
    conv.send_message = AsyncMock(return_value=NS(id=1))
    conv.get_response = AsyncMock(return_value=NS(id=5, reply_to_msg_id=2))
    with pytest.raises(MenuMismatch):
        asyncio.run(
            Reader(client, NS(id=7), router.service).consult(1, "/markets " + URL)
        )


def test_production_no_fakes():
    from pathlib import Path

    import polygun_bridge

    for file in Path(polygun_bridge.__file__).parent.rglob("*.py"):
        assert not any(
            name in file.read_text()
            for name in ("FakeTransport", "RecordingReceiver", "unittest.mock")
        )


def test_runtime_to_private_dispatcher(router, monkeypatch):
    """Actual dispatcher, models, SQL and registry, both network transports mocked."""
    from aiogram import Bot, Dispatcher
    from aiogram.types import Chat, Update, User
    from aiogram.types import Message as AiogramMessage

    from polygun_bridge import runtime

    router.handle(1, "/sources add -42 public_channel demo")
    handlers = []
    client = MagicMock()
    client.connect = AsyncMock()
    client.disconnect = AsyncMock()
    client.is_connected.return_value = True
    client.is_user_authorized = AsyncMock(return_value=True)
    client.get_me = AsyncMock(return_value=NS(id=1))
    client.get_entity = AsyncMock(return_value=NS(bot=True, id=7, username="synthetic"))
    client.on.side_effect = lambda _: handlers.append
    conv = client.conversation.return_value.__aenter__.return_value
    client.get_messages = AsyncMock(return_value=[])
    conv.send_message = AsyncMock(return_value=NS(id=2))
    conv.get_response = AsyncMock(return_value=message(URL + "\nYES: 33¢\nNO: 67¢"))
    answer = AsyncMock()
    monkeypatch.setattr(runtime, "client_from_env", lambda: client)
    monkeypatch.setattr(Bot, "get_me", AsyncMock())
    monkeypatch.setattr(Bot, "send_message", AsyncMock())
    monkeypatch.setattr(AiogramMessage, "answer", answer)
    monkeypatch.setenv("MANAGEMENT_BOT_TOKEN", "8:offline")
    monkeypatch.setenv("POLYGUN_BOT_USERNAME", "synthetic")
    monkeypatch.setenv("POLYGUN_BOT_ID", "7")

    async def poll(dp, bot, **kwargs):
        await router.registry.connect("polygun")
        await handlers[0](
            NS(chat_id=-42, id=15, out=False, raw_text=URL, date=datetime.now(UTC))
        )
        msg = AiogramMessage(
            message_id=3,
            date=datetime.now(UTC),
            chat=Chat(id=1, type="private"),
            from_user=User(id=1, is_bot=False, first_name="test"),
            text="/markets 1",
        )
        await dp.feed_update(bot, Update(update_id=1, message=msg))

    monkeypatch.setattr(Dispatcher, "start_polling", poll)

    async def run():
        client.disconnected = asyncio.Future()
        await runtime.run(router)

    asyncio.run(run())
    assert "0.33" in answer.await_args.args[0]
    assert answer.await_args.kwargs["protect_content"]
    assert (
        router.db.execute("SELECT state FROM consultations").fetchone()[0] == "received"
    )
    conv.send_message.assert_awaited_once_with(URL, link_preview=False)


def test_notification_retry(router, monkeypatch):
    import time

    from aiogram.exceptions import TelegramRetryAfter
    from aiogram.methods import SendMessage

    limited = TelegramRetryAfter(
        method=SendMessage(chat_id=1, text="test"), message="wait", retry_after=5
    )
    bot = NS(send_message=AsyncMock(side_effect=[limited, None]))

    async def run():
        delivery = Delivery(bot, 1, router.prefs)
        await delivery("timeout")
        await delivery("timeout")
        await delivery("emergency_stop")
        after_restart = Delivery(bot, 1, router.prefs)
        await after_restart.flush()
        assert bot.send_message.await_count == 1
        router.prefs.set_enabled("timeout", False)
        now = time.time() + 6
        monkeypatch.setattr(time, "time", lambda: now)
        await after_restart.flush()
        await after_restart.flush()
        assert bot.send_message.await_count == 2
        assert bot.send_message.await_args.args == (1, "emergency_stop")
        assert not Delivery(bot, 1, router.prefs).pending

    asyncio.run(run())


def test_uncertain_notification(router):
    bot = NS(send_message=AsyncMock(side_effect=TimeoutError))
    delivery = Delivery(bot, 1, router.prefs)
    asyncio.run(delivery("restart"))
    asyncio.run(delivery.flush())
    bot.send_message.assert_awaited_once()
    assert not delivery.pending


@pytest.mark.parametrize(
    "forbidden", ["Withdrawal", "Reveal Private Key", "Export Seed Phrase"]
)
def test_unsafe_context(router, forbidden):
    client = MagicMock()
    client.get_messages = AsyncMock(return_value=[message(forbidden)])
    conv = client.conversation.return_value.__aenter__.return_value
    with pytest.raises(MenuMismatch):
        asyncio.run(
            Reader(client, NS(id=7), router.service).consult(1, "/markets " + URL)
        )
    conv.send_message.assert_not_called()
