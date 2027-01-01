"""Offline checks for the production event loop and guarded provider reads."""

import asyncio
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock

import pytest
from telethon.errors import FloodWaitError, SessionPasswordNeededError

from polygun_bridge import login, runtime
from polygun_bridge.database.store import Database
from polygun_bridge.polygun.live import MenuMismatch, Reader
from polygun_bridge.queue.intake import Intake


@pytest.fixture
def router(tmp_path):
    db = Database(tmp_path / "bridge.sqlite")
    try:
        router = runtime.boot(db, 1)
        router.handle(1, "/resume")
        yield router
    finally:
        db.close()


@pytest.fixture
def client(monkeypatch):
    client = MagicMock()
    client.get_messages = AsyncMock(return_value=[])
    client.connect = AsyncMock()
    client.disconnect = AsyncMock()
    client.is_user_authorized = AsyncMock(return_value=True)
    client.get_me = AsyncMock(return_value=NS(id=1, bot=False))
    client.get_entity = AsyncMock(return_value=NS(id=7, username="provider", bot=True))
    monkeypatch.setattr(runtime, "client_from_env", lambda: client)
    monkeypatch.setenv("POLYGUN_OWNER_ID", "1")
    monkeypatch.setenv("POLYGUN_BOT_ID", "7")
    monkeypatch.setenv("POLYGUN_BOT_USERNAME", "provider")
    return client


@pytest.mark.parametrize(
    "error", ["bot", "other", "bool", "unauthorized", "wrong_id", "username", "human"]
)
def test_fail_before_polling(router, client, error):
    account = client.get_me.return_value
    provider = client.get_entity.return_value
    if error == "bot":
        account.bot = True
    elif error == "other":
        account.id = 2
    elif error == "bool":
        account.id = True
    elif error == "unauthorized":
        client.is_user_authorized.return_value = False
    elif error == "wrong_id":
        provider.id = 9
    elif error == "username":
        provider.username = "another"
    else:
        provider.bot = False
    with pytest.raises(PermissionError):
        asyncio.run(runtime.run(router))
    client.disconnect.assert_awaited_once()
    client.on.assert_not_called()


def test_connect_timeout_closes_client(router, client):
    client.connect.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        asyncio.run(runtime.run(router))
    client.disconnect.assert_awaited_once()


def test_login_2fa(client, monkeypatch):
    monkeypatch.setattr(login, "client_from_env", lambda: client)
    monkeypatch.setattr(login.getpass, "getpass", lambda prompt: "offline")
    client.is_user_authorized.return_value = False
    client.send_code_request = AsyncMock(return_value=NS(phone_code_hash="offline"))
    client.sign_in = AsyncMock(side_effect=[SessionPasswordNeededError(None), None])
    asyncio.run(login.login())
    assert client.sign_in.await_count == 2
    client.disconnect.assert_awaited_once()


def test_flood_survives_reopen(router, client):
    client.get_messages = AsyncMock(side_effect=FloodWaitError(None, capture=30))
    other = Database(router.db.path)
    try:
        for db in (router.db, other):
            reader = Reader(client, NS(id=7), runtime.boot(db, 1).service)
            with pytest.raises(MenuMismatch):
                asyncio.run(reader.consult(1, "/balance"))
        client.get_messages.assert_awaited_once()
    finally:
        other.close()


@pytest.mark.parametrize(
    "case", ["stop", "timeout", "wrong_reply", "wrong_sender", "revoked"]
)
def test_interrupted_request(router, client, case):
    router.handle(1, "/sources add -42 public_group feed")
    Intake(router.db, router.sources).accept(
        source_telegram_id="-42",
        telegram_message_id=5,
        body="https://polymarket.com/event/test",
    )
    context = client.conversation.return_value
    conv = context.__aenter__.return_value
    if case == "revoked":

        async def revoke():
            router.handle(1, "/sources off -42")
            return conv

        context.__aenter__.side_effect = revoke
    conv.send_message = AsyncMock(return_value=NS(id=3))

    async def response(sent):
        if case == "stop":
            router.handle(1, "/stop")
        if case == "timeout":
            raise TimeoutError
        return NS(
            chat_id=7,
            id=4,
            sender_id=6 if case == "wrong_sender" else 7,
            out=False,
            reply_to_msg_id=2 if case == "wrong_reply" else 3,
            raw_text="test",
        )

    conv.get_response = AsyncMock(side_effect=response)
    reader = Reader(client, NS(id=7), router.service)
    with pytest.raises(TimeoutError if case == "timeout" else MenuMismatch):
        asyncio.run(reader.consult(1, "/markets 1"))
    if case == "revoked":
        conv.send_message.assert_not_awaited()
    else:
        assert "suspended" in router.handle(1, "/history")
    assert not router.db.execute("SELECT 1 FROM polygun_responses").fetchone()


def test_disconnect_releases_polling(router, client, monkeypatch):
    bot = NS(
        id=8,
        get_me=AsyncMock(),
        send_message=AsyncMock(),
        session=NS(close=AsyncMock()),
    )
    monkeypatch.setenv("MANAGEMENT_BOT_TOKEN", "offline")

    async def poll(*args, **kwargs):
        client.disconnected.set_result(None)
        await asyncio.Event().wait()

    monkeypatch.setattr(
        runtime, "build_dispatcher", lambda *args: (bot, NS(start_polling=poll))
    )

    async def run():
        client.disconnected = asyncio.Future()
        await runtime.run(router)

    with pytest.raises(ConnectionError):
        asyncio.run(run())
    bot.send_message.assert_any_await(1, "telegram_disconnect", protect_content=True)
    bot.session.close.assert_awaited_once()
    client.disconnect.assert_awaited_once()


@pytest.mark.parametrize(
    "case", ["valid", "timeout", "uncorrelated", "revoked", "minimum"]
)
def test_scoped_polygun_read(router, client, case):
    from polygun_bridge.polygun.navigation import VERIFIED
    from polygun_bridge.providers import configured

    assert not VERIFIED
    registry = configured(
        client,
        router.service,
        {"POLYGUN_BOT_USERNAME": "provider", "POLYGUN_BOT_ID": "7"},
    )
    router.registry = registry
    router.handle(1, "/sources add -42 public_group feed")
    Intake(router.db, router.sources).accept(
        source_telegram_id="-42",
        telegram_message_id=5,
        body=("amount: 1\n" if case == "minimum" else "")
        + "https://polymarket.com/event/test",
    )
    context = client.conversation.return_value
    conv = context.__aenter__.return_value
    if case == "revoked":

        async def revoke():
            router.handle(1, "/sources off -42")
            return conv

        context.__aenter__.side_effect = revoke
    conv.send_message = AsyncMock(return_value=NS(id=2))
    conv.get_response = AsyncMock(
        return_value=NS(
            id=3,
            chat_id=7,
            sender_id=7,
            out=False,
            raw_text="offline",
            reply_to_msg_id=None if case == "uncorrelated" else 2,
        )
    )
    if case == "timeout":
        conv.get_response.side_effect = TimeoutError

    async def simulate():
        await registry.start()
        assert registry.actions() == {"/markets"} and not registry.actions(buttons=True)
        for text in (
            "/orders",
            "/balance",
            "/portfolio",
            "/withdraw",
            "/transfer",
            "/export",
        ):
            with pytest.raises(PermissionError):
                await registry.consult(1, text)
        with pytest.raises(ValueError):
            await registry.consult(1, "/markets")
        with pytest.raises(PermissionError):
            await registry.consult(9, "/markets 1")
        if case == "valid":
            assert "correlata" in await registry.consult(1, "/markets 1")
        else:
            with pytest.raises(
                {
                    "timeout": TimeoutError,
                    "uncorrelated": MenuMismatch,
                    "revoked": PermissionError,
                    "minimum": ValueError,
                }[case]
            ):
                await registry.consult(1, "/markets 1")
        await registry.shutdown()

    asyncio.run(simulate())
    if case in ("minimum", "revoked"):
        conv.send_message.assert_not_awaited()
    else:
        conv.send_message.assert_awaited_once()
    assert not router.db.execute("SELECT 1 FROM polygun_responses").fetchone()
    row = router.db.execute(
        "SELECT provider,account,state FROM consultations"
    ).fetchone()
    if case == "minimum":
        assert row is None
    else:
        assert tuple(row) == (
            "polygun",
            "1",
            "correlated" if case == "valid" else "suspended",
        )
