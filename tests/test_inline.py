import asyncio
import time
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock
from hashlib import sha256
import pytest
from telethon import Button
from telethon.tl.custom.messagebutton import MessageButton
from polygun_bridge.security import inline
from polygun_bridge.polygun.catalog import RULES
from polygun_bridge.providers import configured
from polygun_bridge.providers.base import Manifest, Capability, State, Evidence, Result
from polygun_bridge.providers.registry import Registry
from polygun_bridge.database.store import Database
from polygun_bridge.runtime import boot


def control(text, data=b"sample", url=None):
    return NS(text=text, data=data, url=url, click=AsyncMock())


def screen(buttons):
    return NS(
        sender_id=7,
        chat_id=7,
        id=11,
        out=False,
        buttons=buttons,
        fwd_from=None,
        via_bot_id=None,
        reply_to_msg_id=None,
        raw_text="ignored",
    )


@pytest.fixture
def reg(tmp_path):
    db = Database(tmp_path / "db")
    service = boot(db, 1).service
    service.resume(1)
    client = MagicMock()
    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    r = configured(
        client, service, {"POLYGUN_BOT_USERNAME": "synthetic", "POLYGUN_BOT_ID": "7"}
    )
    asyncio.run(r.connect("polygun"))
    yield r
    db.close()


@pytest.mark.parametrize(
    "label",
    [
        "Export Private Key",
        "Export Key",
        "Export Seed Phrase",
        "Reveal Private Key",
        "Withdraw",
        "Withdrawal",
        "Prelievo di fondi",
        "Wιthdraw".replace("ι", "i"),
        "ＷＩＴＨＤＲＡＷ",
        "Retrait",
        "提款",
        "Вывод",
        "سحب",
        "wIth\u200bdraw",
    ],
)
def test_forbidden(label, monkeypatch):
    item = control(label)
    args = ("p", 7, "1", "main", "read")
    monkeypatch.setattr(
        inline, "_REVIEWED", {(*args, label, sha256(item.data).hexdigest())}
    )
    rules = {label: inline.Category.INFO}
    assert inline.describe(item, rules)[3] == inline.Category.DENY
    with pytest.raises(PermissionError):
        asyncio.run(inline.press(*args, item, rules))
    item.click.assert_not_awaited()


@pytest.mark.parametrize(
    "item",
    [
        control("Wallet", b"withdraw"),
        control("Wallet", b"changed"),
        control("Wallet", url="https://example.org/withdraw"),
        control("Buy"),
        control("Settings"),
        control("unknown"),
        control("未知"),
    ],
)
def test_unapproved(item, reviewed_fixture):
    with pytest.raises(PermissionError):
        asyncio.run(
            inline.press("polygun", 7, "3", "dashboard", "balance", item, RULES)
        )
    item.click.assert_not_awaited()


def test_no_production_pins():
    assert not inline.authorized(
        "polygun", 7, "3", "dashboard", "balance", control("Wallet", b"test"), RULES
    )


def test_telethon_types():
    for original, kind in [
        (Button.inline("Next", b"page2"), "callback"),
        (Button.url("Visit", "https://example.org"), "url"),
        (Button.switch_inline("Query", "search"), "input"),
    ]:
        b = MessageButton(None, original, None, None, 1)
        assert inline.describe(b, RULES)[1] == kind


def test_observe(reg):
    item = control("Future")
    msg = screen([[control("Full"), control("Open"), control("Closed")], [item]])
    reg.observe(msg)
    reg.observe(msg)
    assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 1
    assert reg.db.execute("SELECT menu FROM screens").fetchone()[0] == "portfolio"
    assert (
        reg.db.execute(
            "SELECT classification FROM controls WHERE label='Future'"
        ).fetchone()[0]
        == "unknown"
    )
    item.data = b"changed"
    reg.observe(msg)
    msg.buttons = []
    reg.observe(msg)
    assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 3
    assert "storico" in reg.catalog_page(1)
    item.click.assert_not_awaited()
    with pytest.raises(PermissionError):
        reg.catalog_page(9)


def test_multiple_and_secrets(reg):
    catalog = reg.slots["polygun"].adapter.catalog
    secret = "a" * 64
    marker = "sample-sensitive-target"
    msg = screen([])
    msg.raw_text = secret
    catalog.observe(
        msg,
        keyboards=[
            [[control(secret)]],
            [
                [
                    control("Next", marker.encode()),
                    control("Visit", None, "https://example.org/" + marker),
                ]
            ],
        ],
    )
    assert reg.db.execute("SELECT max(keyboard) FROM controls").fetchone()[0] == 1
    dump = "".join(reg.db._conn.iterdump())
    assert secret not in dump and marker not in dump and "example.org" not in dump
    assert "navigation" in dump


def test_reconnect(reg):
    async def run():
        await reg.manage(1, ["off", "polygun"])
        reg.observe(screen([[control("Next")]]))
        assert not reg.actions()
        assert "connesso" in await reg.manage(1, ["on", "polygun"])
        slot = reg.slots["polygun"]
        slot.connected = False
        slot.retry_at = time.time() - 1
        reg.retry_due()
        await slot.reconnect
        assert slot.connected
        assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 0

    asyncio.run(run())


def test_extra_read_view(reg):
    capability = Capability(state=State.YES, evidence=(Evidence.TEST,))
    m = Manifest(
        id="other",
        name="Other",
        adapter="1",
        mapping="1",
        views={"view_available": "balance"},
        capabilities={"view_available": capability, "withdraw": capability},
    )
    adapter = NS(
        manifest=m,
        connect=AsyncMock(),
        read=AsyncMock(return_value=Result(state="unknown")),
    )
    reg.register(adapter)
    asyncio.run(reg.connect("other"))
    reg.control(1, ["select", "other"])
    assert reg.actions() == {"/view_available"}
    asyncio.run(reg.consult(1, "/view_available"))
    adapter.read.assert_awaited_once_with("view_available", None)


def test_local_pagination(reg, monkeypatch):
    from aiogram.types import Update, Message, Chat, User, CallbackQuery
    from datetime import UTC, datetime
    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher
    from polygun_bridge.management_bot.commands import ManagementRouter

    reg.observe(screen([[control("Next") for _ in range(13)]]))
    router = ManagementRouter(reg.service)
    router.registry = reg
    bot, dp = build_dispatcher(router, "8:offline", reg)
    edit = AsyncMock()
    monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
    monkeypatch.setattr(Message, "edit_text", edit)
    msg = Message(
        message_id=3,
        date=datetime.now(UTC),
        chat=Chat(id=1, type="private"),
        text="page",
    )

    async def run():
        for user, data in [
            (2, "catalog:polygun:2"),
            (1, "catalog:other:2"),
            (1, "catalog:polygun:2"),
        ]:
            q = CallbackQuery(
                id="1",
                from_user=User(id=user, is_bot=False, first_name="test"),
                message=msg,
                chat_instance="local",
                data=data,
            )
            await dp.feed_update(bot, Update(update_id=1, callback_query=q))
        await bot.session.close()

    asyncio.run(run())
    edit.assert_awaited_once()
    assert "/inline 2" in edit.await_args.args[0]
    assert reg.db.execute("SELECT COUNT(*) FROM consultations").fetchone()[0] == 0


def test_expired_wait_does_not_retry_unrelated_failures(reg):
    slot = reg.slots["polygun"]
    slot.connected = False
    slot.adapter.connect = AsyncMock(side_effect=ValueError)
    slot.adapter.retry_at = lambda: time.time() - 1
    asyncio.run(reg.connect("polygun"))
    assert slot.retry_at == 0


def test_form_and_isolation(reg):
    msg = screen([])
    msg.reply_markup = NS(force_reply=True)
    reg.observe(msg)
    msg.sender_id = 9
    msg.id = 12
    reg.observe(msg)
    assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 1
    assert "input" in reg.catalog_page(1)
    with pytest.raises(PermissionError):
        reg.catalog_page(2)


def test_revision_browser(reg):
    from polygun_bridge.management_bot.commands import ManagementRouter

    router = ManagementRouter(reg.service)
    router.registry = reg
    msg = screen([[control("Next"), control("Mystery")]])
    reg.observe(msg)
    msg.edit_date = "edit"
    assert reg.observe(msg) is None
    assert "Nessuna variazione" in router.handle(1, "/changes 2")
    msg.buttons = [[control("Next", b"other")], [control("Wallet")]]
    assert reg.observe(msg) == "keyboard_changed"
    assert reg.observe(msg) is None
    report = router.handle(1, "/changes 3")
    for term in ("aggiunto", "rimosso", "destinazione", "/screen 2"):
        assert term in report
    assert "Mystery" not in router.handle(1, "/screen 1")
    assert "/screen 3" in router.handle(1, "Schermate")
    assert "test sintetico" in router.handle(1, "Capacità")
    assert "rifiutata" in router.handle(1, "/screen 999")
    with pytest.raises(PermissionError):
        router.handle(7, "/screen 1")
    reg.selected = "other"
    assert "Wallet" not in router.handle(1, "/screen 3")


def test_ambiguous_menu(reg):
    msg = screen([[control(x) for x in ("Open", "Full", "Closed", "Full")]])
    assert reg.observe(msg) == "menu_ambiguous"
    assert reg.db.execute("SELECT menu FROM screens").fetchone()[0] == "ambiguous"


@pytest.mark.parametrize(
    "reason", ["duplicate", "foreign", "wrong_parent", "ok", "denied"]
)
def test_scoped_association(reg, reason):
    catalog = reg.slots["polygun"].adapter.catalog
    b = control("Withdraw" if reason == "denied" else "Next")
    msg = screen([[control("Full"), control("Open"), control("Closed"), b]])
    if reason == "duplicate":
        msg.buttons[0].append(b)
    origin = catalog.observe(msg)
    reply = screen([])
    reply.id = 12
    reply.reply_to_msg_id = 10 if reason == "wrong_parent" else 11
    target = catalog.observe(reply)
    if reason == "foreign":
        catalog.scope = ("polygun", "2")
    assert catalog.associate(origin, b, target) == (reason == "ok")
    assert not catalog.associate(origin, b, target)
    assert not catalog.associate(origin, b, origin)
    b.click.assert_not_awaited()


def test_retry_cycle(reg, monkeypatch):
    slot = reg.slots["polygun"]
    reg.notify = AsyncMock()
    slot.connected = False
    slot.adapter.connect = AsyncMock(
        side_effect=[ConnectionError, TimeoutError, ConnectionError, None]
    )
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())

    async def run():
        await reg.connect("polygun")
        assert slot.retry_at > time.time()
        reg.retry_due()
        assert slot.reconnect is None
        slot.retry_at = time.time() - 1
        reg.retry_due()
        await slot.reconnect
        assert slot.connected and not slot.retry_at
        assert [x.args[0] for x in reg.notify.await_args_list] == [
            "provider_offline",
            "provider_recovered",
        ]

    asyncio.run(run())


def test_on_during_flood(reg):
    from polygun_bridge.polygun.wait import deadline_key

    slot = reg.slots["polygun"]
    slot.adapter.connect = AsyncMock()
    reg.db.set_setting(deadline_key(7), str(time.time() + 60))

    async def run():
        await reg.manage(1, ["off", "polygun"])
        assert "tentativo" in await reg.manage(1, ["on", "polygun"])
        slot.adapter.connect.assert_not_awaited()
        assert not reg.actions()

    asyncio.run(run())


def test_local_history_callback(reg, monkeypatch):
    from aiogram.types import Update, Message, Chat, User, CallbackQuery
    from datetime import UTC, datetime
    from polygun_bridge.management_bot.aiogram_bind import (
        build_dispatcher,
        history_links,
    )
    from polygun_bridge.management_bot.commands import ManagementRouter

    msg = screen([[control("Next")]])
    reg.observe(msg)
    router = ManagementRouter(reg.service)
    router.registry = reg
    bot, dp = build_dispatcher(router, "8:offline", reg)
    answer = AsyncMock()
    monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
    monkeypatch.setattr(Message, "answer", answer)
    message = Message(
        message_id=3,
        date=datetime.now(UTC),
        chat=Chat(id=1, type="private"),
        text="page",
    )
    data = history_links(router.handle(1, "/menus")).inline_keyboard[0][0].callback_data

    async def run():
        for user, payload in [(2, data), (1, "history:withdraw:1"), (1, data)]:
            q = CallbackQuery(
                id="1",
                from_user=User(id=user, is_bot=False, first_name="test"),
                message=message,
                chat_instance="local",
                data=payload,
            )
            await dp.feed_update(bot, Update(update_id=1, callback_query=q))
        await bot.session.close()

    asyncio.run(run())
    answer.assert_awaited_once()
    assert (
        "Next" in answer.await_args.args[0]
        and answer.await_args.kwargs["protect_content"]
    )
    msg.buttons[0][0].click.assert_not_awaited()
