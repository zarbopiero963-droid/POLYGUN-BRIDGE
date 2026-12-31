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
