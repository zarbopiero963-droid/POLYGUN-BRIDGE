import asyncio
import subprocess
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock

import pytest
from cryptography.fernet import InvalidToken

from polygun_bridge.cli import main
from polygun_bridge.core.updates import apply_with_rollback
from polygun_bridge.database.store import Database
from polygun_bridge.management_bot.aiogram_bind import command_names, private_owner
from polygun_bridge.parsers.messages import parse_message, valid_market
from polygun_bridge.polygun.catalog import MenuMismatch
from polygun_bridge.polygun.live import Reader
from polygun_bridge.queue.intake import Intake
from polygun_bridge.runtime import boot
from polygun_bridge.security.archive import backup, restore

URL = "https://polymarket.com/event/test"


@pytest.fixture
def router(tmp_path):
    db = Database(tmp_path / "db")
    r = boot(db, 1)
    r.handle(1, "/sources add -42 public_group group")
    r.handle(1, "/resume")
    yield r
    db.close()


@pytest.mark.parametrize(
    "url",
    [
        "http://polymarket.com/event/a",
        "https://polymarket.com.evil/event/a",
        "https://evil/polymarket.com",
        "https://x@polymarket.com/event/a",
        URL + "?a",
        URL + "\n",
        URL + "/..",
        URL + "%00",
        "https://polymarket.com:443/event/a",
        "https://polymarket.com\\@bad/event/a",
    ],
)
def test_url(url):
    assert not valid_market(url)


@pytest.mark.parametrize(
    "body",
    [
        "{}",
        URL + " " + URL,
        "amount: NaN\n" + URL,
        "amount: 1\n" + URL,
        '{"url":"' + URL + '","url":"' + URL + '"}',
    ],
)
def test_invalid(body):
    from polygun_bridge.polygun.fees import MIN_ORDER_USD

    assert parse_message(body, minimum=MIN_ORDER_USD).status != "accepted"


def test_json():
    assert (
        parse_message('{"url":"' + URL + '","sport":"football"}').fields["sport"]
        == "football"
    )


def accept(r, n=1, body=URL, chat="-42", **kw):
    return Intake(r.db, r.sources).accept(
        source_telegram_id=chat, telegram_message_id=n, body=body, **kw
    )["state"]


def test_intake(router):
    assert accept(router, chat="99") == "rejected"
    assert accept(router) == "queued"
    assert accept(router, body=URL + "x") == "duplicate"
    assert accept(router, 2) == "duplicate"
    router.handle(1, "/sources remove -42")
    assert accept(router, 3) == "rejected"


def test_stale(router):
    assert (
        accept(router, received_at=datetime.now(UTC) - timedelta(days=1)) == "suspended"
    )


def test_owner(router):
    with pytest.raises(PermissionError):
        router.handle(2, "/resume")
    assert not private_owner(NS(chat=NS(type="group", id=1), from_user=NS(id=1)), 1)
    assert len(command_names()) >= 17
    router.handle(1, "/notify timeout off")
    assert not router.prefs.enabled("timeout")


@pytest.mark.parametrize("cmd", ["/pause", "/stop"])
def test_restart(router, cmd):
    accept(router)
    router.handle(1, cmd)
    db = Database(router.db.path)
    r = boot(db, 1)
    assert r.service.status()["paused"]
    if cmd == "/stop":
        r.handle(1, "/resume")
        assert r.service.status()["emergency_stop"]
        assert "suspended" in r.handle(1, "/history")
    assert accept(r, 2) == "rejected"
    db.close()


def test_archive(router, tmp_path):
    accept(router)
    key = tmp_path / "key"
    main(["keygen", str(key)])
    file = tmp_path / "sealed"
    backup(router.db.path, file, key)
    assert URL.encode() not in file.read_bytes()
    target = tmp_path / "restored"
    restore(file, target, key)
    db = Database(target)
    assert boot(db, 1).service.status()["paused"]
    assert db.execute("SELECT state FROM requests").fetchone()[0] == "suspended"
    db.close()
    with pytest.raises(FileExistsError):
        restore(file, target, key)
    file.write_bytes(file.read_bytes()[:-10])
    with pytest.raises(InvalidToken):
        restore(file, tmp_path / "bad", key)
    key.chmod(0o644)
    with pytest.raises(PermissionError):
        backup(router.db.path, tmp_path / "unsafe", key)


@pytest.mark.parametrize("fail", [True, False])
def test_update(tmp_path, fail):
    path = tmp_path / "db"
    Database(path).close()
    key = tmp_path / "key"
    main(["keygen", str(key)])
    link = tmp_path / "current"
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    link.symlink_to(old)

    def check():
        assert link.resolve() == new
        if fail:
            path.write_bytes(b"broken")
            raise RuntimeError

    try:
        apply_with_rollback(link, new, path, tmp_path / "archive", key, check)
    except RuntimeError:
        assert fail
    assert link.resolve() == (old if fail else new)
    db = Database(path)
    assert db.integrity_ok()
    db.close()


@pytest.mark.parametrize("failure", [True, False])
def test_consult(router, failure):
    accept(router)
    client = MagicMock()
    conv = client.conversation.return_value.__aenter__.return_value
    client.get_messages = AsyncMock(return_value=[])
    conv.send_message = AsyncMock(return_value=NS(id=1))
    conv.get_response = AsyncMock(
        return_value=NS(
            sender_id=7,
            out=False,
            raw_text="synthetic",
            id=2,
            entities=[],
            buttons=[],
            reply_to_msg_id=1,
            chat_id=7,
            fwd_from=None,
            via_bot_id=None,
            date=datetime.now(UTC),
            edit_date=None,
        )
    )
    if failure:
        conv.get_response.side_effect = TimeoutError
    from polygun_bridge.providers import configured

    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    reader = configured(
        client,
        router.service,
        {"POLYGUN_BOT_USERNAME": "synthetic", "POLYGUN_BOT_ID": "7"},
    )
    router.registry = reader
    asyncio.run(reader.connect("polygun"))
    if failure:
        with pytest.raises(TimeoutError):
            asyncio.run(reader.consult(1, "/markets 1"))
    else:
        asyncio.run(reader.consult(1, "/markets 1"))
    conv.send_message.assert_awaited_once_with(URL, link_preview=False)
    assert ("suspended" if failure else "unknown") in router.handle(1, "/history")
    with pytest.raises(PermissionError):
        asyncio.run(reader.consult(1, "/buy"))


def test_scripts():
    for name in ("install", "update", "backup", "stage", "tls"):
        subprocess.run(["sh", "-n", f"scripts/{name}.sh"], check=True)


def test_fees():
    from decimal import Decimal as D

    from polygun_bridge.polygun.fees import support_fee

    assert support_fee(D("1.10"), D(".90"), buy=True) == D(".011")
    assert support_fee(D("1.10"), D(".91"), buy=True) == D(".0055")
    assert support_fee(D("1.10"), D(".99"), buy=False) == D(".011")


def test_migration(router):
    db = router.db
    db.execute("DELETE FROM schema_migrations WHERE version>=3")
    db.execute("DROP TRIGGER source_audit")
    db.execute("DROP TRIGGER notification_audit")
    for table in (
        "controls",
        "screens",
        "snapshots",
        "mappings",
        "consultations",
        "provider_accounts",
    ):
        db.execute("DROP TABLE " + table)
    db.commit()
    db.migrate()
    db.migrate()
    assert db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] == 4
    assert router.sources.is_authorized("-42")


def test_log():
    import logging

    from polygun_bridge.core.logging_setup import JsonFormatter, SecretRedactingFilter

    record = logging.makeLogRecord({"msg": "otp=synthetic password=example"})
    SecretRedactingFilter().filter(record)
    assert "synthetic" not in JsonFormatter().format(record)


def test_system(router):
    assert "cpu_percent" in router.handle(1, "/system")


@pytest.mark.parametrize("mismatch", [False, True])
def test_menu(router, mismatch, reviewed_fixture):
    client = MagicMock()
    buttons = [
        NS(data=b"test", text=t, click=AsyncMock())
        for t in ("Portfolio", "Wallet", "Limit Orders", "Search Markets")
    ]
    if mismatch:
        buttons.pop()
    client.get_messages = AsyncMock(
        return_value=[
            NS(
                out=False,
                sender_id=7,
                chat_id=7,
                fwd_from=None,
                via_bot_id=None,
                buttons=[buttons],
                id=2,
            )
        ]
    )
    conv = client.conversation.return_value.__aenter__.return_value
    conv.get_response = AsyncMock(
        return_value=NS(
            out=False,
            sender_id=7,
            raw_text="synthetic",
            id=3,
            reply_to_msg_id=2,
            chat_id=7,
            fwd_from=None,
            via_bot_id=None,
        )
    )
    reader = Reader(client, NS(id=7), router.service)
    if mismatch:
        with pytest.raises(MenuMismatch):
            asyncio.run(reader.consult(1, "/balance"))
        buttons[1].click.assert_not_awaited()
    else:
        asyncio.run(reader.consult(1, "/balance"))
        buttons[1].click.assert_awaited_once()


def test_flood(router):
    from telethon.errors import FloodWaitError

    client = MagicMock()
    client.get_messages = AsyncMock(
        side_effect=FloodWaitError(request=None, capture=30)
    )
    reader = Reader(client, NS(id=7), router.service)
    for _ in range(2):
        with pytest.raises(MenuMismatch):
            asyncio.run(reader.consult(1, "/balance"))
    assert client.get_messages.await_count == 1


def test_config(tmp_path):
    key, src, dest, out = [
        str(tmp_path / n) for n in ("key", "config", "archive", "out")
    ]
    main(["keygen", key])
    with open(src, "w") as f:
        f.write("OFFLINE=1")
    main(["seal-config", src, dest, "--key", key])
    main(["unseal-config", dest, out, "--key", key])
    assert (tmp_path / "out").read_text() == "OFFLINE=1"
    with pytest.raises(ValueError):
        restore(dest, tmp_path / "other", key)


def test_thresholds(router):
    router.handle(1, "/settings min_ram_mb 64")
    router.handle(1, "/settings min_ram_mb -1")
    assert router.thresholds()["min_free_ram"] == 64 * 1048576


def test_runtime(router, monkeypatch):
    from polygun_bridge import runtime

    async def simulate():
        client = MagicMock()
        client.connect = AsyncMock()
        client.disconnect = AsyncMock()
        client.is_user_authorized = AsyncMock(return_value=True)
        client.get_me = AsyncMock(return_value=NS(id=1))
        client.get_entity = AsyncMock(
            return_value=NS(id=7, username="synthetic", bot=True)
        )
        client.disconnected = asyncio.Future()
        handlers = []
        client.on.side_effect = lambda _: handlers.append
        bot = NS(
            id=8,
            get_me=AsyncMock(),
            send_message=AsyncMock(),
            session=NS(close=AsyncMock()),
        )

        async def poll(*args, **kw):
            for chat in (-42, -42, -43, 777000):
                await handlers[0](
                    NS(
                        chat_id=chat,
                        id=1,
                        out=False,
                        date=datetime.now(UTC),
                        raw_text=URL,
                    )
                )

        monkeypatch.setattr(runtime, "client_from_env", lambda: client)
        monkeypatch.setattr(
            runtime, "build_dispatcher", lambda *a: (bot, NS(start_polling=poll))
        )
        monkeypatch.setenv("POLYGUN_BOT_ID", "7")
        monkeypatch.setenv("POLYGUN_BOT_USERNAME", "synthetic")
        monkeypatch.setenv("MANAGEMENT_BOT_TOKEN", "offline")
        assert not await runtime.run(router)
        assert router.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 1
        client.disconnect.assert_awaited_once()
        bot.session.close.assert_awaited_once()

    asyncio.run(simulate())


def test_matrix():
    import re
    from pathlib import Path

    lines = Path("docs/REQUIREMENTS_MATRIX.md").read_text().splitlines()
    rows = [line.split(" | ") for line in lines if re.match(r"^R\d+\.", line)]
    assert {int(r[1]) for r in rows} == set(range(1, 31))
    assert len({r[0] for r in rows}) == len(rows)
    assert all(len(r) == 10 and all(r) for r in rows)


def test_session_security(tmp_path, monkeypatch):
    from polygun_bridge.runtime import client_from_env

    path = tmp_path / "test.session"
    path.touch()
    path.chmod(0o644)
    monkeypatch.setenv("TELEGRAM_SESSION_PATH", str(path))
    with pytest.raises(PermissionError):
        client_from_env()


def test_offline_default(monkeypatch):
    from polygun_bridge import runtime

    monkeypatch.delenv("POLYGUN_ENABLE_NETWORK", raising=False)
    monkeypatch.setattr(
        runtime, "client_from_env", lambda: pytest.fail("unexpected network")
    )
    runtime.main()


def test_dispatcher_private_messages(router, monkeypatch):
    from aiogram.types import Chat, Message, Update, User

    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher

    async def simulate():
        answer = AsyncMock()
        monkeypatch.setattr(Message, "answer", answer)
        bot, dp = build_dispatcher(router, "1:" + "offline")
        try:

            async def send(user, kind, cmd, age=0):
                msg = Message(
                    message_id=7,
                    date=datetime.now(UTC) - timedelta(seconds=age),
                    chat=Chat(id=user, type=kind),
                    from_user=User(id=user, is_bot=False, first_name="test"),
                    text=cmd,
                )
                await dp.feed_update(bot, Update(update_id=1, message=msg))

            await send(2, "private", "/stop")
            await send(1, "group", "/stop")
            answer.assert_not_awaited()
            await send(1, "private", "/stop")
            await send(1, "private", "/clear", 3600)
            assert router.service.status()["emergency_stop"]
            await send(1, "private", "/clear")
            assert router.service.status()["paused"]
            assert not router.service.status()["emergency_stop"]
            assert answer.await_count == 2
        finally:
            await bot.session.close()

    asyncio.run(simulate())
