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


def test_edited_dashboard(router, monkeypatch, reviewed_read):
    from polygun_bridge.polygun import navigation
    from polygun_bridge.providers import polygun

    bindings = {
        (7, "balance", b"Wallet"): lambda msg: msg.raw_text.startswith(
            "Tradable Balance:"
        )
    }
    for module in (navigation, polygun):
        monkeypatch.setattr(module, "VERIFIED", bindings)
    client = MagicMock()
    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    buttons = [
        NS(data=t.encode(), button=NS(), text=t, click=AsyncMock())
        for t in navigation.OBSERVED
    ]
    anchor = NS(
        out=False,
        id=4,
        raw_text="before",
        chat_id=7,
        edit_date=None,
        date=datetime.now(UTC),
        buttons=[buttons],
        sender_id=7,
    )
    client.get_messages = AsyncMock(return_value=[anchor])

    async def click():
        handler = client.add_event_handler.call_args.args[0]
        edited = message("Tradable Balance: $7.00")
        edited.edit_date = datetime.now(UTC)
        await handler(NS(id=4, chat_id=7, message=edited))

    buttons[3].click.side_effect = click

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
    assert (
        router.db.execute(
            "SELECT response_screen FROM controls WHERE label='Wallet' AND change_kind='added'"
        ).fetchone()[0]
        == 2
    )
    client.remove_event_handler.assert_called_once()


@pytest.mark.parametrize(
    "failure", ["start", "restart", "late", "lost", "timeout", "none"]
)
def test_activation(tmp_path, failure, monkeypatch):
    monkeypatch.setattr("scripts.activate.time.sleep", lambda delay: None)
    marker = tmp_path / ("ready-" + "a" * 32)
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
        if calls.count("is-active") == 12 and args[0] == "is-active":
            if failure == "late":
                raise RuntimeError("late failure")
            if failure == "lost":
                marker.unlink()
        if args[0] == "start" and link.resolve() == new and failure == "start":
            raise RuntimeError
        if args[0] == "show":
            if args[2] == "ActiveState":
                return "inactive"
            return (
                "other"
                if failure == "restart" and calls.count("show") > 1
                else "a" * 32
            )

    def check():
        db = Database(path)
        db.set_setting("revision", "new")
        db.close()
        if failure != "timeout":
            marker.touch()

    if failure == "none":
        activate(new, path, key, check, lambda: None, ctl)
    else:
        with pytest.raises(TimeoutError if failure == "timeout" else RuntimeError):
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
    client.get_messages = AsyncMock(return_value=[])
    conv = client.conversation.return_value.__aenter__.return_value
    conv.send_message = AsyncMock(return_value=NS(id=1))
    conv.get_response = AsyncMock(
        return_value=NS(
            id=5, reply_to_msg_id=2, chat_id=7, sender_id=7, out=False, raw_text=URL
        )
    )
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
    client.get_messages = AsyncMock(return_value=[])
    client.connect = AsyncMock()
    client.disconnect = AsyncMock()
    client.is_connected.return_value = True
    client.is_user_authorized = AsyncMock(return_value=True)
    client.get_me = AsyncMock(return_value=NS(id=1))
    client.get_entity = AsyncMock(return_value=NS(bot=True, id=7, username="synthetic"))
    client.on.side_effect = lambda _: handlers.append
    conv = client.conversation.return_value.__aenter__.return_value
    conv.send_message = AsyncMock(return_value=NS(id=2))
    from telethon.tl.types import MessageReplyHeader

    reply = message(URL + "\nYES: 33¢\nNO: 67¢")
    reply.reply_to = MessageReplyHeader(reply_to_msg_id=2)
    conv.get_response = AsyncMock(return_value=reply)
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
        event = NS(
            chat_id=7,
            id=99,
            message=NS(
                chat_id=7,
                id=99,
                out=False,
                sender_id=7,
                buttons=[[NS(text="Markets", data=b"offline")]],
            ),
        )
        await handlers[0](event)
        event.message.buttons = []
        event.message.edit_date = datetime.now(UTC)
        await handlers[1](event)
        assert (
            router.db.execute(
                "SELECT count(*) FROM controls WHERE change_kind='removed'"
            ).fetchone()[0]
            == 1
        )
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
        signal = NS(
            chat_id=-42,
            id=16,
            out=False,
            raw_text=URL + " Over 2.5 YES",
            date=datetime.now(UTC),
        )
        router.handle(1, '/signals -42 {"notify":false}')
        before = Bot.send_message.await_count
        await handlers[0](signal)
        assert before == Bot.send_message.await_count
        await dp.feed_update(
            bot,
            Update(update_id=2, message=msg.model_copy(update={"text": "/signal 2"})),
        )
        assert "unverified_market" in answer.await_args.args[0]
        await handlers[1](signal)
        assert before == Bot.send_message.await_count
        assert "edited" in router.handle(1, "/signal 2")
        await dp.feed_update(bot, Update(update_id=1, message=msg))

    monkeypatch.setattr(Dispatcher, "start_polling", poll)

    async def run():
        client.disconnected = asyncio.Future()
        await runtime.run(router)

    asyncio.run(run())
    assert "correlata" in answer.await_args.args[0]
    assert "0.33" not in answer.await_args.args[0]
    assert not router.db.execute("SELECT 1 FROM snapshots").fetchone()
    assert answer.await_args.kwargs["protect_content"]
    assert (
        router.db.execute("SELECT state FROM consultations").fetchone()[0]
        == "correlated"
    )
    conv.send_message.assert_awaited_once_with(URL, link_preview=False)


def test_lookup_flood_restart(router, monkeypatch):
    from polygun_bridge.polygun import wait

    clock = [1000]
    monkeypatch.setattr(wait.time, "time", lambda: clock[0])
    client = NS(
        get_entity=AsyncMock(
            side_effect=[
                FloodWaitError(None, capture=60),
                NS(id=7, username="synthetic", bot=True),
            ]
        )
    )

    async def cycle(expected):
        db = Database(router.db.path)
        try:
            reg = configured(
                client,
                boot(db, 1).service,
                {"POLYGUN_BOT_USERNAME": "synthetic", "POLYGUN_BOT_ID": "7"},
            )
            await reg.start()
            assert reg.slots["polygun"].connected is expected
            await reg.shutdown()
        finally:
            db.close()

    asyncio.run(cycle(False))
    clock[0] += 59
    asyncio.run(cycle(False))
    client.get_entity.assert_awaited_once()
    clock[0] += 2
    asyncio.run(cycle(True))
    assert client.get_entity.await_count == 2


@pytest.mark.parametrize(
    "cmd,line,expected",
    [
        ("balance", "Tradable Balance: $2.1020", "2.1020"),
        ("orders", "Open Limit Orders: 13 USD", "13"),
        ("portfolio", "Total PnL: -$2.20", "-2.20"),
        ("markets", URL, URL),
    ],
)
def test_visible_no_click(router, cmd, line, expected):
    client = MagicMock()
    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    client.get_messages = AsyncMock(
        return_value=[message(line + "\nother private text")]
    )
    reg = configured(
        client,
        router.service,
        {
            "POLYGUN_BOT_USERNAME": "synthetic",
            "POLYGUN_BOT_ID": "7",
            "POLYGUN_VISIBLE_READS": "1",
        },
    )

    async def read():
        await reg.start()
        assert "/" + cmd in reg.actions(buttons=True)
        result = await reg.consult(1, "/" + cmd)
        assert expected in result and "private text" not in result
        await reg.shutdown()

    asyncio.run(read())
    client.conversation.assert_not_called()
    original = router.db.execute("SELECT original FROM snapshots").fetchone()[0]
    assert "private text" not in original


@pytest.mark.parametrize(
    "line",
    [
        "YES: 33",
        "YES: $0.30\nYES: 35¢",
        "YES: $33¢",
        "Liquidity: 20",
        "Volume: 25 EUR",
        "NO: 0.5",
    ],
)
def test_ambiguous_units(line):
    assert extract("markets", message(line), URL) is None


def test_price_not_selection():
    from polygun_bridge.mapping import normalize

    payload = extract(
        "markets",
        message(
            "Over 2.5 YES\nYES: 34.540¢\nNO: 65¢\nLiquidity: $20.01\nVolume: 30 USD"
        ),
        URL,
    )
    record = normalize(payload)
    assert record.quoted_values["yes"] == "34.540¢"
    assert str(record.yes) == "0.34540" and str(record.no) == "0.65"
    assert str(record.liquidity) == "20.01" and str(record.volume) == "30"
    assert not any(
        (
            record.selection,
            record.period,
            record.line,
            record.event_id,
            record.market_id,
        )
    )
    assert "quoted_values" not in record.model_dump()


def test_notification_retry_persistent(router):
    from aiogram.exceptions import TelegramRetryAfter
    from aiogram.methods import SendMessage

    bot = NS(
        send_message=AsyncMock(
            side_effect=TelegramRetryAfter(
                method=SendMessage(chat_id=1, text="test"),
                message="test",
                retry_after=60,
            )
        )
    )
    for _ in range(2):
        assert not asyncio.run(Delivery(bot, 1, router.prefs)("timeout"))
    bot.send_message.assert_awaited_once()


@pytest.mark.parametrize("case", ["unreferenced", "multiple", "other"])
def test_market_correlation(router, case):
    client = MagicMock()
    client.get_messages = AsyncMock(return_value=[])
    conv = client.conversation.return_value.__aenter__.return_value
    conv.send_message = AsyncMock(return_value=NS(id=2))
    link = {"unreferenced": URL, "multiple": URL + " " + URL + "2", "other": URL + "2"}[
        case
    ]
    conv.get_response = AsyncMock(
        return_value=NS(
            chat_id=7,
            sender_id=7,
            out=False,
            id=3,
            reply_to_msg_id=None if case == "unreferenced" else 2,
            raw_text=link + "\nYES: 50¢",
        )
    )
    with pytest.raises(MenuMismatch):
        asyncio.run(
            Reader(client, NS(id=7), router.service).consult(1, "/markets " + URL)
        )
    assert not router.db.execute("SELECT * FROM snapshots").fetchone()


def test_gate_released_only_while_connected(router, tmp_path, monkeypatch):
    from polygun_bridge import runtime

    monkeypatch.setattr(runtime, "PREFIX", tmp_path)
    monkeypatch.setenv("INVOCATION_ID", "a" * 32)
    (tmp_path / "maintenance").mkdir()
    with pytest.raises(ConnectionError):
        asyncio.run(runtime.readiness(router.db, lambda: False))
    assert not list(tmp_path.glob("ready-*"))


def test_recent_balance_dispatcher(router, monkeypatch):
    from aiogram.types import Chat, Update, User
    from aiogram.types import Message as Incoming

    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher

    async def simulate():
        client = MagicMock()
        client.get_entity = AsyncMock(
            return_value=NS(id=7, username="synthetic", bot=True)
        )
        client.get_messages = AsyncMock(
            return_value=[message("Tradable Balance: $0.33")]
        )
        reg = configured(
            client,
            router.service,
            {
                "POLYGUN_BOT_USERNAME": "synthetic",
                "POLYGUN_BOT_ID": "7",
                "POLYGUN_VISIBLE_READS": "1",
            },
        )
        await reg.start()
        bot, dp = build_dispatcher(router, "8:offline", reg)
        answer = AsyncMock()
        monkeypatch.setattr(Incoming, "answer", answer)
        try:
            cmd = Incoming(
                message_id=3,
                date=datetime.now(UTC),
                chat=Chat(id=1, type="private"),
                from_user=User(id=1, is_bot=False, first_name="test"),
                text="/balance",
            )
            await dp.feed_update(bot, Update(update_id=1, message=cmd))
            assert "recente" in answer.await_args.args[0]
            assert "0.33" in answer.await_args.args[0]
            assert answer.await_args.kwargs["protect_content"]
            assert (
                router.db.execute("SELECT state FROM consultations").fetchone()[0]
                == "received"
            )
            assert (
                router.db.execute("SELECT kind FROM snapshots").fetchone()[0]
                == "balance"
            )
            client.conversation.assert_not_called()
        finally:
            await reg.shutdown()
            await bot.session.close()

    asyncio.run(simulate())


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


def test_legacy_notification_wait(router, monkeypatch):
    import time

    until = time.time() + 300
    router.db.set_setting("notifications/until/1", str(until))
    bot = NS(send_message=AsyncMock())

    async def simulate():
        delivery = Delivery(bot, 1, router.prefs)
        await delivery("keyboard_changed")
        await delivery("keyboard_changed")
        bot.send_message.assert_not_awaited()
        restarted = Delivery(bot, 1, router.prefs)
        monkeypatch.setattr(time, "time", lambda: until + 1)
        assert await restarted.flush() == "keyboard_changed"
        await restarted.flush()
        bot.send_message.assert_awaited_once_with(
            1, "keyboard_changed", protect_content=True
        )

    asyncio.run(simulate())
