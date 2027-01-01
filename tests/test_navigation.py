"""Owner-reported labels. All bytes and screen content here are synthetic."""

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock

import pytest
from telethon import Button, events
from telethon.tl.custom import MessageButton

from polygun_bridge.database.store import Database
from polygun_bridge.polygun import navigation as nav
from polygun_bridge.polygun.live import Reader
from polygun_bridge.queue.intake import Intake
from polygun_bridge.runtime import boot


def inline(name, data=b"offline"):
    return MessageButton(None, Button.inline(name, data), None, None, 2)


def message(**fields):
    return NS(
        **(
            {
                "id": 2,
                "chat_id": 7,
                "sender_id": 7,
                "out": False,
                "raw_text": "offline",
                "edit_date": None,
            }
            | fields
        )
    )


@pytest.fixture
def router(tmp_path):
    db = Database(tmp_path / "db")
    try:
        r = boot(db, 1)
        r.handle(1, "/resume")
        yield r
    finally:
        db.close()


@pytest.mark.parametrize(
    ("name", "action"),
    [
        ("🔍 Markets", "markets"),
        ("Search Markets", "markets"),
        ("Markets", "markets"),
        ("📂 Portfolio", "portfolio"),
        ("Wallet 💰", "balance"),
        ("📋 Limit Orders", "orders"),
    ],
)
def test_one_label_is_enough_to_recognize_but_not_to_click(name, action, monkeypatch):
    button = inline(name)
    with pytest.raises(nav.UnverifiedButton):
        nav.select_button(7, action, [button])
    monkeypatch.setattr(nav, "VERIFIED", {(7, action, b"offline"): lambda reply: True})
    assert nav.select_button(7, action, [button])[0] is button
    with pytest.raises(nav.MenuMismatch):
        nav.select_button(9, action, [button])


def test_observed_keyboard(monkeypatch):
    buttons = [
        inline("🔍 Markets" if n == "Markets" else n, bytes([i]))
        for i, n in enumerate(nav.OBSERVED)
    ]
    assert len(buttons) == 16
    monkeypatch.setattr(
        nav, "VERIFIED", {(7, "markets", bytes([0])): lambda reply: True}
    )
    assert nav.select_button(7, "markets", buttons)[0] is buttons[0]
    with pytest.raises(nav.MenuMismatch):
        nav.select_button(7, "markets", buttons + [inline("Search Markets")])


@pytest.mark.parametrize(
    "name",
    [
        "Withdraw",
        "Transfer",
        "Prelievo",
        "Export Private Key",
        "Seed Phrase",
        "Wallet Transfer",
        "Smart Wallets",
        "Wallet\u200b",
        "Copy Trade",
        "Casino",
        "Settings",
        "未知",
    ],
)
def test_other_labels_never_authorized(name, monkeypatch):
    monkeypatch.setattr(
        nav, "VERIFIED", {(7, "balance", b"offline"): lambda reply: True}
    )
    with pytest.raises(nav.MenuMismatch):
        nav.select_button(7, "balance", [inline(name)])


@pytest.mark.parametrize(
    "cmd", ["/withdraw", "/transfer", "/export", "/seed", "/buy", "/sell"]
)
def test_forbidden_commands_never_open_conversation(router, cmd):
    client = MagicMock()
    with pytest.raises(nav.MenuMismatch):
        asyncio.run(Reader(client, NS(id=7), router.service).consult(1, cmd))
    client.conversation.assert_not_called()


@pytest.mark.parametrize(
    "case", ["unknown", "url", "duplicate", "shared", "wrong_action"]
)
def test_reject_unsafe_buttons(router, monkeypatch, case):
    client = MagicMock()
    buttons = [inline("Wallet")]
    if case == "url":
        buttons = [
            MessageButton(
                None, Button.url("Wallet", "https://example.invalid"), None, None, 2
            )
        ]
    if case == "duplicate":
        buttons.append(inline("💰 Wallet", b"other"))
    if case == "shared":
        buttons.append(inline("Withdraw"))
    if case != "unknown":
        action = "portfolio" if case == "wrong_action" else "balance"
        monkeypatch.setattr(
            nav, "VERIFIED", {(7, action, b"offline"): lambda reply: True}
        )
    click = AsyncMock()
    monkeypatch.setattr(MessageButton, "click", click)
    client.get_messages = AsyncMock(return_value=[message(buttons=[buttons])])
    with pytest.raises(nav.MenuMismatch):
        asyncio.run(Reader(client, NS(id=7), router.service).consult(1, "/balance"))
    click.assert_not_awaited()


@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "stale",
        "unchanged",
        "wrong_sender",
        "unknown",
        "two",
        "both",
        "stopped",
        "wrong_id",
        "wrong_chat",
        "wrong_reference",
    ],
)
def test_exact_edit_before_click_returns(router, case, monkeypatch, reviewed_read):
    client = MagicMock()
    button = inline("Wallet")
    client.get_messages = AsyncMock(
        return_value=[message(buttons=[[button]], raw_text="home")]
    )
    conv = client.conversation.return_value.__aenter__.return_value
    monkeypatch.setattr(
        nav,
        "VERIFIED",
        {(7, "balance", b"offline"): lambda reply: reply.raw_text == "offline"},
    )

    async def click():
        handler, builder = client.add_event_handler.call_args.args
        assert isinstance(builder, events.MessageEdited)
        edited = message(edit_date=datetime.now(UTC))
        if case == "stale":
            edited.edit_date -= timedelta(days=1)
        if case == "unchanged":
            edited.raw_text = "home"
        if case == "wrong_sender":
            edited.sender_id = 9
        if case == "wrong_id":
            edited.id = 3
        if case == "wrong_chat":
            edited.chat_id = 8
        if case == "wrong_reference":
            edited.reply_to_msg_id = 99
        if case == "unknown":
            edited.raw_text = "unrecognized"
        if case == "stopped":
            router.handle(1, "/stop")
        for _ in range(2 if case == "two" else 1):
            await handler(NS(id=edited.id, chat_id=edited.chat_id, message=edited))

    async def response(anchor):
        if case == "both":
            return message(id=3, reply_to_msg_id=anchor)
        if case in ("wrong_id", "wrong_chat"):
            raise TimeoutError
        await asyncio.Event().wait()

    conv.get_response = response
    monkeypatch.setattr(button, "click", click)
    task = Reader(client, NS(id=7), router.service).consult(1, "/balance")
    if case == "valid":
        asyncio.run(task)
    else:
        with pytest.raises(
            TimeoutError if case in ("wrong_chat", "wrong_id") else nav.MenuMismatch
        ):
            asyncio.run(task)
    client.remove_event_handler.assert_called_once_with(
        *client.add_event_handler.call_args.args
    )
    assert router.db.execute("SELECT COUNT(*) FROM polygun_responses").fetchone()[
        0
    ] == int(case == "valid")


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"reply_to_msg_id": None},
        {"reply_to_msg_id": 1},
        {"reply_to_msg_id": 2, "chat_id": 9},
        {"reply_to_msg_id": 2, "id": 2},
        {"reply_to_msg_id": 2, "out": True},
        {"reply_to_msg_id": 2, "fwd_from": object()},
        {"reply_to_msg_id": 2, "raw_text": " "},
    ],
)
def test_ambiguous_url_suspended(router, fields):
    router.handle(1, "/sources add -42 public_group feed")
    Intake(router.db, router.sources).accept(
        source_telegram_id="-42",
        telegram_message_id=1,
        body="https://polymarket.com/event/test",
    )
    client = MagicMock()
    client.get_messages = AsyncMock(return_value=[])
    conv = client.conversation.return_value.__aenter__.return_value
    conv.send_message = AsyncMock(return_value=NS(id=2))
    conv.get_response = AsyncMock(return_value=message(**({"id": 3} | fields)))
    with pytest.raises(nav.MenuMismatch):
        asyncio.run(Reader(client, NS(id=7), router.service).consult(1, "/markets 1"))
    assert "suspended" in router.handle(1, "/history")
    for table in ("markets", "polygun_responses"):
        assert not router.db.execute(f"SELECT 1 FROM {table}").fetchone()
