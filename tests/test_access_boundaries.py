"""Offline checks with real library objects, no Telegram credentials or sockets."""

import asyncio
import os
import stat
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from aiogram.types import Chat, Message, Update, User
from cryptography.fernet import Fernet

from polygun_bridge.core.service import BridgeService
from polygun_bridge.database.store import Database
from polygun_bridge.management_bot.aiogram_bind import build_dispatcher, private_owner
from polygun_bridge.management_bot.commands import ManagementRouter
from polygun_bridge.security.access import AccessDenied, read_private
from polygun_bridge.security.archive import cipher, config_snapshot
from polygun_bridge.telegram.receiver import build_telethon_client
from polygun_bridge.telegram.wiring import assert_session_private


def command():
    return Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=Chat(id=1, type="private"),
        from_user=User(id=1, is_bot=False, first_name="Test"),
        text="/resume",
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"from_user": None},
        {"from_user": User(id=1, is_bot=True, first_name="Bot")},
        {"chat": Chat(id=1, type="group")},
        {"chat": Chat(id=2, type="private")},
        {"sender_chat": Chat(id=-1, type="channel")},
        {"via_bot": User(id=2, is_bot=True, first_name="Bot")},
        {"sender_business_bot": User(id=2, is_bot=True, first_name="Bot")},
        {"forward_origin": object()},
    ],
)
def test_require_direct_private_sender(changes):
    assert not private_owner(command().model_copy(update=changes), 1)


@pytest.mark.parametrize("bad", [True, 1.0, "1"])
def test_no_coercion_at_dispatch_boundary(bad):
    msg = command()
    sender = msg.from_user.model_copy(update={"id": bad})
    chat = msg.chat.model_copy(update={"id": bad})
    assert not private_owner(msg.model_copy(update={"from_user": sender}), 1)
    assert not private_owner(msg.model_copy(update={"chat": chat}), 1)
    assert not private_owner(msg, bad)


def test_dispatcher_rejects_stranger_without_reply(tmp_path, monkeypatch):
    db = Database(tmp_path / "state.sqlite")
    service = BridgeService(db, 1)
    service.pause(1)
    router = ManagementRouter(service)
    answer = AsyncMock()
    monkeypatch.setattr(Message, "answer", answer)

    async def run():
        bot, dp = build_dispatcher(router, "1:offline")
        try:
            msg = command()
            stranger = msg.model_copy(
                update={"from_user": User(id=2, is_bot=False, first_name="Test")}
            )
            await dp.feed_update(bot, Update(update_id=1, message=stranger))
            answer.assert_not_awaited()
            assert service.status()["paused"]
            await dp.feed_update(bot, Update(update_id=2, message=msg))
            answer.assert_awaited_once()
            assert not service.status()["paused"]
        finally:
            await bot.session.close()

    try:
        asyncio.run(run())
    finally:
        db.close()


@pytest.mark.parametrize(
    "method", ["start", "resume", "pause", "emergency_stop", "clear_emergency"]
)
def test_rejected_transition_is_side_effect_free(tmp_path, method):
    db = Database(tmp_path / "state.sqlite")
    try:
        service = BridgeService(db, 1)
        if method == "clear_emergency":
            service.emergency_stop(1, "test")
        before = db._conn.total_changes
        args = ("test",) if method == "emergency_stop" else ()
        with pytest.raises(AccessDenied):
            getattr(service, method)(True, *args)
        assert db._conn.total_changes == before
    finally:
        db.close()


@pytest.mark.parametrize("suffix", ["", "-wal", "-shm", "-journal"])
def test_session_and_sidecars_refuse_executable_file(tmp_path, suffix):
    path = tmp_path / "test.session"
    (tmp_path / (path.name + suffix)).touch(mode=0o700)
    with pytest.raises(PermissionError):
        assert_session_private(str(path))


def test_telethon_checks_effective_filename(tmp_path):
    base = tmp_path / "client"
    file = base.with_suffix(".session")
    file.touch(mode=0o600)
    file.chmod(0o644)
    with pytest.raises(PermissionError):
        build_telethon_client(1, "offline", str(base))
    assert file.stat().st_size == 0
    file.unlink()
    tmp_path.chmod(0o755)
    with pytest.raises(PermissionError):
        build_telethon_client(1, "offline", str(base))
    assert not file.exists()


def test_telethon_creates_private_session_offline(tmp_path):
    async def run():
        client = build_telethon_client(1, "offline", str(tmp_path / "client"))
        try:
            assert not client.is_connected()
            assert stat.S_IMODE((tmp_path / "client.session").stat().st_mode) == 0o600
        finally:
            client.session.close()

    asyncio.run(run())


def test_refuse_foreign_uid(tmp_path, monkeypatch):
    path = tmp_path / "data"
    path.touch(mode=0o600)
    other = path.stat().st_uid + 1
    monkeypatch.setattr(os, "geteuid", lambda: other)
    with pytest.raises(PermissionError):
        read_private(path)


@pytest.mark.parametrize(
    "kind", ["symlink", "hardlink", "fifo", "directory", "executable"]
)
def test_unsafe_archive_inputs(tmp_path, kind):
    key = tmp_path / "archive.key"
    key.write_bytes(Fernet.generate_key())
    key.chmod(0o600)
    source = tmp_path / "input"
    if kind == "symlink":
        source.symlink_to(key)
    elif kind == "hardlink":
        source.hardlink_to(key)
    elif kind == "fifo":
        os.mkfifo(source, mode=0o600)
    elif kind == "directory":
        source.mkdir(mode=0o700)
    else:
        source.touch(mode=0o700)
    with pytest.raises(PermissionError):
        cipher(source)
    target = tmp_path / "output"
    with pytest.raises(PermissionError):
        config_snapshot(source, target, key)
    assert not target.exists()


@pytest.mark.parametrize("configured", ["", "0", "-1", "1.0", "True", "１２"])
def test_runtime_rejects_bad_owner_before_initialization(
    tmp_path, monkeypatch, configured
):
    from polygun_bridge import runtime

    db = tmp_path / "unused.sqlite"
    monkeypatch.setenv("POLYGUN_DB", str(db))
    monkeypatch.setenv("POLYGUN_OWNER_ID", configured)
    monkeypatch.setenv("POLYGUN_ENABLE_NETWORK", "0")
    with pytest.raises(SystemExit, match="POLYGUN_OWNER_ID"):
        runtime.main()
    assert not db.exists()
