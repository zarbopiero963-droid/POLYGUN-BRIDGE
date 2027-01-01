"""Offline recovery, races and cleanup. No real Telegram transport."""

import asyncio
import sqlite3
import ssl
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiogram.types import Chat, Message, Update, User
from telethon import errors

from polygun_bridge.cli import main
from polygun_bridge.database.store import Database, create_schema_reference
from polygun_bridge.management_bot.aiogram_bind import build_dispatcher
from polygun_bridge.providers import configured
from polygun_bridge.providers.base import Capability, Evidence, Manifest, Result, State
from polygun_bridge.providers.registry import Registry
from polygun_bridge.queue.intake import Intake
from polygun_bridge.runtime import boot
from polygun_bridge.security.archive import backup, restore


class Probe:
    def __init__(self, key):
        self.manifest = Manifest(
            id=key,
            name=key,
            adapter="1",
            mapping="1",
            capabilities={
                "markets": Capability(state=State.YES, evidence=(Evidence.TEST,))
            },
        )
        self.connect = AsyncMock()
        self.close = AsyncMock()
        self.read = AsyncMock(return_value=Result(state="unknown"))


@pytest.fixture
def router(tmp_path):
    db = Database(tmp_path / "db")
    try:
        r = boot(db, 1)
        r.handle(1, "/resume")
        r.handle(1, "/sources add -42 public_group feed")
        Intake(db, r.sources).accept(
            source_telegram_id="-42",
            telegram_message_id=5,
            body="amount: 2\nhttps://polymarket.com/event/test",
        )
        r.registry = Registry(r.service)
        for key in ("a", "b"):
            r.registry.register(Probe(key), timeout=1)
        yield r
    finally:
        db.close()


def history(router):
    return [
        tuple(row)
        for row in router.db.execute(
            "SELECT id,state,retry_of FROM consultations ORDER BY id"
        )
    ]


@pytest.mark.parametrize("error", [ConnectionError, TimeoutError])
def test_retry_is_manual_and_one_shot(router, error):
    async def simulate():
        reg = router.registry
        await reg.start()
        a = reg.slots["a"].adapter
        a.read.side_effect = error
        with pytest.raises(error):
            await reg.consult(1, "/markets 1")
        assert history(router) == [(1, "suspended", None)]
        a.close.assert_awaited_once()
        a.read.side_effect = None
        await reg.set_enabled(1, "a", True)
        a.read.assert_awaited_once()
        with pytest.raises(sqlite3.IntegrityError):
            await reg.consult(1, "/markets 1")
        await reg.consult(1, "/retry 1")
        with pytest.raises(PermissionError):
            await reg.consult(1, "/retry 1")
        a.read.return_value = Result(state="correlated")
        await reg.consult(1, "/retry 2")
        with pytest.raises(PermissionError):
            await reg.consult(1, "/retry 3")
        assert history(router) == [
            (1, "suspended", None),
            (2, "unknown", 1),
            (3, "correlated", 2),
        ]
        assert a.read.await_count == 3
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.mark.parametrize(
    "case",
    [
        "owner",
        "provider",
        "stale",
        "source",
        "minimum",
        "pause",
        "stop",
        "direct",
        "invalid",
    ],
)
def test_retry_guards(router, case):
    async def simulate():
        reg = router.registry
        await reg.start()
        await reg.consult(1, "/markets" if case == "direct" else "/markets 1")
        if case == "provider":
            reg.control(1, ["select", "b"])
        if case == "stale":
            router.db.execute("UPDATE messages SET received_at='2001-01-01'")
            router.db.commit()
        if case == "source":
            router.handle(1, "/sources off -42")
        if case == "minimum":
            reg.slots["a"].adapter.manifest.minimum = "3"
        if case in ("pause", "stop"):
            router.handle(1, "/" + case)
        with pytest.raises((ValueError, PermissionError)):
            await reg.consult(
                2 if case == "owner" else 1,
                "/retry 1 extra" if case == "invalid" else "/retry 1",
            )
        assert len(history(router)) == 1
        reg.slots["a"].adapter.read.assert_awaited_once()
        reg.slots["b"].adapter.read.assert_not_awaited()
        await reg.shutdown()

    asyncio.run(simulate())


def test_retry_concurrent_connections(router):
    async def simulate():
        reg = router.registry
        await reg.start()
        await reg.consult(1, "/markets 1")
        other_db = Database(router.db.path)
        try:
            other = Registry(type(router.service)(other_db, 1))
            other.register(Probe("a"))
            await other.connect("a")
            started = asyncio.Event()
            release = asyncio.Event()

            async def block(*args):
                started.set()
                await release.wait()
                return Result(state="correlated")

            reg.slots["a"].adapter.read.side_effect = block
            task = asyncio.create_task(reg.consult(1, "/retry 1"))
            await asyncio.wait_for(started.wait(), 1)
            with pytest.raises(PermissionError):
                await other.consult(1, "/retry 1")
            with pytest.raises(sqlite3.IntegrityError):
                await other.consult(1, "/markets 1")
            other.slots["a"].adapter.read.assert_not_awaited()
            release.set()
            await task
            assert history(router) == [(1, "unknown", None), (2, "correlated", 1)]
            await other.shutdown()
        finally:
            other_db.close()
            await reg.shutdown()

    asyncio.run(simulate())


def test_exhaustion_and_telegram_reactivation(router, monkeypatch):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"].adapter
        a.connect.side_effect = [ConnectionError, TimeoutError, ConnectionError, None]
        await reg.connect("a")
        assert not reg.actions() and a.connect.await_count == a.close.await_count == 3
        bot, dp = build_dispatcher(router, "1:offline", reg)
        monkeypatch.setattr(Message, "answer", AsyncMock())

        async def send(n, text, actor=1):
            msg = Message(
                message_id=n,
                date=datetime.now(UTC),
                chat=Chat(id=actor, type="private"),
                from_user=User(id=actor, is_bot=False, first_name="test"),
                text=text,
            )
            await dp.feed_update(bot, Update(update_id=n, message=msg))

        try:
            await send(1, "/providers on a", 2)
            assert not reg.actions()
            await send(2, "/providers on a")
            assert reg.actions() == {"/markets"}
            a.read.assert_not_awaited()
            await send(3, "/markets 1")
            await send(4, "/retry 1", 2)
            assert a.read.await_count == 1
            await send(5, "/retry 1")
            assert a.read.await_count == 2
            assert history(router) == [(1, "unknown", None), (2, "unknown", 1)]
        finally:
            await reg.shutdown()
            await bot.session.close()

    asyncio.run(simulate())


@pytest.mark.parametrize("phase", ["connect", "read"])
def test_off_on_during_io(router, phase):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"].adapter
        b = reg.slots["b"].adapter
        entered = asyncio.Event()
        released = asyncio.Event()
        trace = []

        async def block(*args):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                trace.append("cancelled")

        async def close():
            trace.append("closing")
            await released.wait()
            trace.append("closed")

        await reg.connect("b")
        a.close.side_effect = close
        if phase == "read":
            await reg.connect("a")
            a.read.side_effect = block
            task = asyncio.create_task(reg.consult(1, "/markets 1"))
        else:
            a.connect.side_effect = block
            task = asyncio.create_task(reg.connect("a"))
        await asyncio.wait_for(entered.wait(), 1)
        off = asyncio.create_task(reg.set_enabled(1, "a", False))
        await asyncio.sleep(0)
        assert not reg.actions()

        async def reconnect():
            trace.append("connected")

        a.connect.side_effect = reconnect
        on = asyncio.create_task(reg.set_enabled(1, "a", True))
        reg.control(1, ["select", "b"])
        await reg.consult(1, "/markets 1")
        assert not on.done()
        b.close.assert_not_awaited()
        released.set()
        await asyncio.gather(on, off)
        if phase == "read":
            with pytest.raises(asyncio.CancelledError):
                await task
            assert history(router)[0] == (1, "suspended", None)
        else:
            await task
        assert trace == ["cancelled", "closing", "closed", "connected"]
        assert all(slot.connected for slot in reg.slots.values())
        await reg.shutdown()
        await reg.shutdown()
        b.close.assert_awaited_once()
        assert a.close.await_count == 2
        assert not reg.actions()

    asyncio.run(simulate())


def test_cleanup_failure_isolated(router):
    async def simulate():
        reg = router.registry
        await reg.start()
        a = reg.slots["a"].adapter
        a.close.side_effect = RuntimeError
        assert "chiusura fallita" in await reg.set_enabled(1, "a", False)
        await reg.set_enabled(1, "a", True)
        assert not reg.actions()
        reg.control(1, ["select", "b"])
        await reg.consult(1, "/markets 1")
        a.close.side_effect = None
        await reg.set_enabled(1, "a", True)
        assert reg.slots["a"].connected
        await reg.shutdown()

    asyncio.run(simulate())


def test_shared_client_is_borrowed(router):
    async def simulate():
        client = SimpleNamespace(
            get_entity=AsyncMock(
                return_value=SimpleNamespace(bot=True, id=7, username="offline")
            ),
            disconnect=AsyncMock(),
        )
        reg = configured(
            client,
            router.service,
            {"POLYGUN_BOT_USERNAME": "offline", "POLYGUN_BOT_ID": "7"},
        )
        await reg.start()
        slot = reg.slots["polygun"]
        assert slot.adapter.reader is not None
        await reg.set_enabled(1, "polygun", False)
        assert slot.adapter.reader is None
        await reg.set_enabled(1, "polygun", True)
        assert slot.adapter.reader is not None
        await reg.shutdown()
        assert slot.adapter.reader is None
        client.disconnect.assert_not_awaited()

    asyncio.run(simulate())


def test_v3_history_and_backup(tmp_path):
    path = tmp_path / "v3"
    path.touch(mode=0o600)
    db = sqlite3.connect(path)
    create_schema_reference(db, 3)
    db.executescript("""
    INSERT INTO schema_migrations(version) VALUES(1),(2);
    INSERT INTO service_state(id,version) VALUES(1,'old');
    INSERT INTO provider_accounts(provider,account) VALUES('a','1');
    INSERT INTO consultations(id,provider,account,action,state) VALUES(13,'a','1','/markets','unknown');
    """)
    db.close()
    key = tmp_path / "key"
    main(["keygen", str(key)])
    backup(path, tmp_path / "copy", key)
    restore(tmp_path / "copy", tmp_path / "restored", key)
    for name in (path, tmp_path / "restored"):
        current = Database(name)
        try:
            assert (
                current.execute(
                    "SELECT MAX(version) FROM schema_migrations"
                ).fetchone()[0]
                == 5
            )
            assert tuple(
                current.execute(
                    "SELECT id,state,retry_of FROM consultations"
                ).fetchone()
            ) == (13, "unknown", None)
            assert current.integrity_ok()
        finally:
            current.close()


def test_reboot_requires_fresh_manual_retry(router):
    async def simulate():
        reg = router.registry
        router.db.execute("""INSERT INTO consultations(provider,account,request_id,action,state)
                             VALUES ('a','1',1,'/markets','pending')""")
        router.db.commit()
        boot(router.db, 1)
        await reg.start()
        a = reg.slots["a"].adapter
        assert history(router) == [(1, "suspended", None)]
        a.read.assert_not_awaited()
        await reg.consult(1, "/retry 1")
        assert history(router) == [(1, "suspended", None), (2, "unknown", 1)]
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.mark.parametrize("phase", ["read", "connect"])
def test_shutdown_drains_work_before_closing(router, phase):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"].adapter
        started = asyncio.Event()
        trace = []

        async def hold(*args):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                trace.append("drained")

        async def close():
            trace.append("closed")

        a.close.side_effect = close
        if phase == "read":
            await reg.connect("a")
            a.read.side_effect = hold
            task = asyncio.create_task(reg.consult(1, "/markets 1"))
        else:
            a.connect.side_effect = hold
            task = asyncio.create_task(reg.connect("a"))
        await asyncio.wait_for(started.wait(), 1)
        await reg.shutdown()
        await asyncio.gather(task, return_exceptions=True)
        assert trace == ["drained", "closed"]
        assert not reg.paused("a")
        assert not reg.actions()
        if phase == "read":
            assert history(router) == [(1, "suspended", None)]
        with pytest.raises(PermissionError):
            await reg.set_enabled(1, "a", True)

    asyncio.run(simulate())


def test_retry_history_survives_restore(router, tmp_path):
    async def simulate():
        reg = router.registry
        await reg.start()
        await reg.consult(1, "/markets 1")
        await reg.consult(1, "/retry 1")
        await reg.shutdown()

    asyncio.run(simulate())
    key = tmp_path / "key"
    main(["keygen", str(key)])
    backup(router.db.path, tmp_path / "copy", key)
    restore(tmp_path / "copy", tmp_path / "restored", key)
    restored = Database(tmp_path / "restored")
    try:
        assert history(boot(restored, 1)) == history(router)
        assert (
            restored.execute("SELECT sum(paused) FROM provider_accounts").fetchone()[0]
            == 2
        )
    finally:
        restored.close()


@pytest.mark.parametrize("phase", ["connect", "read"])
def test_restart_backoff_no_replay(router, monkeypatch, phase):
    import time

    clock = [time.time()]
    monkeypatch.setattr(time, "time", lambda: clock[0])
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())

    async def simulate():
        reg = router.registry
        slot = reg.slots["a"]
        if phase == "connect":
            slot.adapter.connect.side_effect = TimeoutError
            await reg.connect("a")
            assert slot.adapter.connect.await_count == 3
        else:
            await reg.connect("a")
            slot.adapter.read.side_effect = TimeoutError
            with pytest.raises(TimeoutError):
                await reg.consult(1, "/markets 1")
        deadline = slot.retry_at
        assert deadline == clock[0] + (30 if phase == "connect" else 5)
        await reg.shutdown()
        db = Database(router.db.path)
        try:
            app = boot(db, 1)
            app.service.resume(1)
            new = Registry(app.service)
            new.notify = AsyncMock()
            a, b = Probe("a"), Probe("b")
            new.register(a)
            new.register(b)
            await new.connect("a")
            await new.connect("b")
            b.connect.assert_awaited_once()
            assert "tentativo" in new.control(1, [])
            a.connect.assert_not_awaited()
            clock[0] = deadline + 1
            app.service.pause(1)
            new.retry_due()
            assert new.slots["a"].reconnect is None
            app.service.resume(1)
            new.retry_due()
            new.retry_due()
            await new.slots["a"].reconnect
            a.connect.assert_awaited_once()
            a.read.assert_not_awaited()
            new.notify.assert_awaited_once_with("provider_recovered")
            assert history(router) == (
                [(1, "suspended", None)] if phase == "read" else []
            )
            await new.shutdown()
        finally:
            db.close()

    asyncio.run(simulate())


def test_retry_limit_and_identity(router, monkeypatch):
    import time

    now = [time.time()]
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())

    async def simulate():
        reg = router.registry
        slot = reg.slots["a"]
        slot.adapter.connect.side_effect = ConnectionError
        for delay in (30, 60, 120, 240, 480, 900, 900):
            await reg.connect("a")
            assert slot.retry_at == now[0] + delay
            now[0] = slot.retry_at
        slot.adapter.connect.side_effect = PermissionError
        await reg.connect("a")
        assert slot.denied and not slot.retry_at
        reg.retry_due()
        assert slot.reconnect is None
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.fixture
def clock(monkeypatch):
    import time

    seconds = [time.time()]
    monkeypatch.setattr(time, "time", lambda: seconds[0])
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    return seconds


@pytest.mark.parametrize(
    "error",
    [
        OSError(),
        EOFError(),
        ConnectionResetError(),
        RuntimeError(),
        errors.ServerError(None, "temporary"),
        errors.TimedOutError(None, "timeout"),
        errors.RpcCallFailError(None),
    ],
)
def test_recover_transport(router, clock, error):
    async def simulate():
        reg = router.registry
        a, b = reg.slots.values()
        a.adapter.connect.side_effect = error
        await reg.connect("a")
        await reg.connect("b")
        assert b.connected and not a.connected
        assert a.retry_at == clock[0] + 30 and a.failures == 1
        clock[0] = a.retry_at
        reg.retry_due()
        await a.reconnect
        assert a.retry_at == clock[0] + 60 and a.failures == 2
        a.adapter.connect.side_effect = None
        clock[0] = a.retry_at
        reg.retry_due()
        await a.reconnect
        assert a.connected and not a.failures and not a.retry_at
        b.adapter.connect.assert_awaited_once()
        b.adapter.close.assert_not_awaited()
        a.adapter.read.assert_not_awaited()
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.mark.parametrize(
    "error,denied",
    [
        (PermissionError(), True),
        (errors.SessionRevokedError(None), True),
        (errors.AuthKeyDuplicatedError(None), True),
        (ValueError(), False),
        (errors.BadRequestError(None, "invalid"), False),
        (ssl.SSLCertVerificationError(), False),
    ],
)
def test_stop_nonrecoverable(router, clock, error, denied):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"]
        a.adapter.connect.side_effect = error
        await reg.connect("a")
        assert a.denied is denied and a.permanent is not denied
        assert not a.retry_at
        clock[0] += 10000
        reg.retry_due()
        await reg.connect("a")
        assert a.reconnect is None
        a.adapter.connect.assert_awaited_once()
        a.adapter.connect.side_effect = None
        await reg.set_enabled(1, "a", True)
        assert a.connected and not a.permanent and not a.denied
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.mark.parametrize("phase", ["connect", "read", "reactivate"])
def test_failed_release_recovery(router, clock, phase):
    async def simulate():
        reg = router.registry
        a, b = reg.slots.values()
        await reg.connect("b")
        a.adapter.close.side_effect = [OSError, RuntimeError, None, None]
        if phase == "connect":
            a.adapter.connect.side_effect = [ConnectionError, None]
            await reg.connect("a")
        else:
            await reg.connect("a")
            if phase == "read":
                a.adapter.read.side_effect = errors.ServerError(None, "timeout")
                with pytest.raises(errors.ServerError):
                    await reg.consult(1, "/markets 1")
            else:
                await reg.set_enabled(1, "a", False)
                await reg.set_enabled(1, "a", True)
        assert a.close_failed and not a.connected and a.retry_at > clock[0]
        while a.adapter.close.await_count < 3:
            assert a.adapter.connect.await_count == 1 and a.retry_at > clock[0]
            clock[0] = a.retry_at
            reg.retry_due()
            await a.reconnect
        assert a.connected and not a.close_failed and b.connected
        assert a.adapter.read.await_count == int(phase == "read")
        b.adapter.close.assert_not_awaited()
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.mark.parametrize("phase", ["connect", "read", "adapter"])
def test_mandatory_wait_survives_restart(router, clock, phase):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"]
        limit = clock[0] + 300
        exc = errors.FloodPremiumWaitError(None, capture=300)
        if phase == "connect":
            a.adapter.connect.side_effect = exc
            await reg.connect("a")
        elif phase == "read":
            await reg.connect("a")
            a.adapter.read.side_effect = exc
            with pytest.raises(errors.FloodError):
                await reg.consult(1, "/markets 1")
        else:
            a.adapter.retry_at = lambda: limit
            await reg.connect("a")
            a.adapter.retry_at = lambda: 0
        attempts = a.adapter.connect.await_count
        assert a.mandatory == a.retry_at == limit
        await reg.set_enabled(1, "a", False)
        await reg.set_enabled(1, "a", True)
        assert a.adapter.connect.await_count == attempts
        await reg.shutdown()
        db = Database(router.db.path)
        try:
            app = boot(db, 1)
            app.service.resume(1)
            new = Registry(app.service)
            adapter = Probe("a")
            new.register(adapter)
            a = new.slots["a"]
            assert a.mandatory == a.retry_at == limit
            db.set_setting("mandatory_wait/a/1", str(limit - 10))
            clock[0] = limit - 1
            await new.set_enabled(1, "a", True)
            assert float(db.get_setting("mandatory_wait/a/1")) == limit
            db.set_setting("mandatory_wait/a/1", str(limit + 10))
            clock[0] = limit
            new.retry_due()
            await a.reconnect
            assert a.retry_at == limit + 10
            adapter.connect.assert_not_awaited()
            clock[0] += 10
            new.retry_due()
            await a.reconnect
            adapter.connect.assert_awaited_once()
            adapter.read.assert_not_awaited()
            assert a.connected and not a.retry_at
            assert history(router) == (
                [(1, "suspended", None)] if phase == "read" else []
            )
            await new.shutdown()
        finally:
            db.close()

    asyncio.run(simulate())


@pytest.mark.parametrize(
    "key", ["telegram/flood/7", "reader_until", "reader_until/polygun/1"]
)
def test_legacy_and_peer_wait(router, clock, key):
    async def simulate():
        client = SimpleNamespace(
            get_entity=AsyncMock(
                return_value=SimpleNamespace(bot=True, id=7, username="offline")
            )
        )
        router.db.set_setting(key, str(clock[0] + 120))
        reg = configured(
            client,
            router.service,
            {"POLYGUN_BOT_USERNAME": "offline", "POLYGUN_BOT_ID": "7"},
        )
        await reg.set_enabled(1, "polygun", True)
        slot = reg.slots["polygun"]
        assert slot.retry_at == clock[0] + 120
        client.get_entity.assert_not_awaited()
        clock[0] += 120
        reg.retry_due()
        await slot.reconnect
        client.get_entity.assert_awaited_once()
        await reg.shutdown()

    asyncio.run(simulate())


def test_deadline_source_error_and_extension(router, clock):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"]
        limit = clock[0] + 120
        a.adapter.retry_at = lambda: limit
        await reg.connect("a")

        def broken():
            raise OSError

        a.adapter.retry_at = broken
        await reg.set_enabled(1, "a", True)
        assert a.retry_at >= limit
        a.adapter.retry_at = lambda: 0
        await reg.set_enabled(1, "a", True)
        a.adapter.connect.assert_not_awaited()
        clock[0] = limit
        reg.retry_due()
        await a.reconnect
        assert a.connected and not a.mandatory
        await reg.shutdown()

    asyncio.run(simulate())


@pytest.mark.parametrize("value", ["nan", "inf", "-5", "malformed"])
def test_invalid_deadline_fails_closed(router, value):
    async def simulate():
        reg = router.registry
        a, b = reg.slots.values()
        router.db.set_setting("mandatory_wait/a/1", value)
        await reg.set_enabled(1, "a", True)
        await reg.connect("b")
        assert a.permanent and not a.connected and b.connected
        a.adapter.connect.assert_not_awaited()
        await reg.shutdown()

    asyncio.run(simulate())


def test_retry_after_during_connection_cycle(router, clock):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"]
        error = OSError()
        error.retry_after = 80
        a.adapter.connect.side_effect = [error, None]
        await reg.connect("a")
        assert a.retry_at == clock[0] + 80
        assert float(router.db.get_setting("mandatory_wait/a/1")) == a.retry_at
        await reg.set_enabled(1, "a", True)
        a.adapter.connect.assert_awaited_once()
        clock[0] += 80
        reg.retry_due()
        await a.reconnect
        assert a.connected
        a.adapter.read.assert_not_awaited()
        await reg.shutdown()

    asyncio.run(simulate())


def test_read_auth_failure_never_replayed(router, clock):
    async def simulate():
        reg = router.registry
        a = reg.slots["a"]
        await reg.connect("a")
        a.adapter.read.side_effect = errors.SessionRevokedError(None)
        with pytest.raises(errors.UnauthorizedError):
            await reg.consult(1, "/markets 1")
        clock[0] += 10000
        reg.retry_due()
        assert a.denied and not a.connected and a.reconnect is None
        a.adapter.read.assert_awaited_once()
        assert history(router) == [(1, "suspended", None)]
        await reg.shutdown()

    asyncio.run(simulate())
