import asyncio
import json
import sqlite3
from decimal import Decimal

import pytest

from polygun_bridge.cli import main
from polygun_bridge.database.store import Database
from polygun_bridge.mapping import menu_status, normalize, save
from polygun_bridge.providers import configured
from polygun_bridge.providers.base import Capability, Evidence, Manifest, Result, State
from polygun_bridge.providers.registry import Registry
from polygun_bridge.runtime import boot
from polygun_bridge.security.archive import backup, restore

data = {
    "kind": "market",
    "original_id": "same",
    "updated_at": "2026-01-01T10:00:00Z",
    "url": "https://example.org/a",
    "yes": "0.123456789012345678901234567890123456789000",
}
raw = json.dumps(data)


class Synthetic:
    def __init__(self, key, mode="received"):
        self.mode = mode
        self.manifest = Manifest(
            id=key,
            name=key,
            adapter="1",
            mapping="v1",
            capabilities={
                "markets": Capability(state=State.YES, evidence=(Evidence.TEST,)),
                "orders": Capability(state=State.NO),
            },
        )

    async def connect(self):
        self.online = True

    async def close(self):
        self.online = False

    async def read(self, action, arg):
        if self.mode == "slow":
            await asyncio.sleep(5)
        if self.mode == "error":
            raise ConnectionError
        return Result(state=self.mode, payload=raw)


@pytest.fixture
def reg(tmp_path):
    db = Database(tmp_path / "db")
    service = boot(db, 1).service
    service.resume(1)
    r = Registry(service)
    for k in ("a", "b"):
        r.register(Synthetic(k), timeout=0.1)
        asyncio.run(r.connect(k))
    yield r
    db.close()


def test_precision():
    assert str(normalize(raw).yes) == data["yes"]
    assert normalize(raw).no is None


@pytest.mark.parametrize(
    "change",
    [
        {"yes": 0.1},
        {"yes": "NaN"},
        {"yes": "1.1"},
        {"odds": "0.9"},
        {"volume": "-1"},
        {"updated_at": "2020-01-01"},
        {"unknown": "x"},
        {"original_id": ""},
    ],
)
def test_schema(change):
    with pytest.raises(ValueError):
        normalize(json.dumps(data | change))


@pytest.mark.parametrize(
    "kind,status",
    [
        ("position", "open"),
        ("position", "closed"),
        ("order", "completed"),
        ("order", "pending"),
        ("history", None),
        ("balance", None),
    ],
)
def test_account(kind, status):
    obj = normalize(
        json.dumps(
            {
                "kind": kind,
                "original_id": "x",
                "updated_at": data["updated_at"],
                "status": status,
                "balance": "2.00",
                "currency": "USD",
                "pnl": "-0.50",
            }
        )
    )
    assert obj.pnl == Decimal("-0.50")


def test_scopes(reg):
    other = Registry(type(reg.service)(reg.db, 2))
    other.register(Synthetic("a"))
    keys = {
        save(reg.db, scope, raw, "v1")
        for scope in (("a", "1"), ("a", "2"), ("b", "1"), ("a", "1"))
    }
    assert len(keys) == 3
    assert reg.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 3
    assert reg.db.execute("SELECT original FROM snapshots").fetchone()[0] == raw
    with pytest.raises(ValueError):
        save(reg.db, ("a", "1"), raw + " ", "v1")
    with pytest.raises(sqlite3.IntegrityError):
        save(reg.db, ("absent", "1"), raw, "v1")


@pytest.mark.parametrize("mode", ["error", "slow", "unknown", "missing", "changed"])
def test_isolation(reg, mode):
    reg.slots["a"].adapter.mode = mode
    if mode in ("error", "slow"):
        with pytest.raises((ConnectionError, TimeoutError)):
            asyncio.run(reg.consult(1, "/markets"))
    else:
        asyncio.run(reg.consult(1, "/markets"))
    reg.control(1, ["select", "b"])
    asyncio.run(reg.consult(1, "/markets"))
    assert [
        r[0] for r in reg.db.execute("SELECT state FROM consultations ORDER BY id")
    ] == ["suspended" if mode in ("slow", "error") else "unknown", "received"]
    assert reg.db.execute("SELECT provider FROM snapshots").fetchone()[0] == "b"


def test_guards(reg):
    with pytest.raises(PermissionError):
        reg.control(2, ["off", "a"])
    with pytest.raises(PermissionError):
        asyncio.run(reg.consult(1, "/orders"))
    assert not configured(None, reg.service, {"BRIDGE_PROVIDERS": "polycopy"}).slots
    reg.control(1, ["off", "a"])
    assert not reg.actions()
    reg.control(1, ["select", "b"])
    assert reg.actions() == {"/markets"}
    reg.service.emergency_stop(1, "test")
    with pytest.raises(PermissionError):
        asyncio.run(reg.consult(1, "/markets"))


def test_restore(reg, tmp_path):
    asyncio.run(reg.consult(1, "/markets"))
    reg.control(1, ["off", "b"])
    db = Database(reg.db.path)
    assert Registry(boot(db, 1).service).paused("b")
    db.close()
    key = tmp_path / "key"
    main(["keygen", str(key)])
    backup(reg.db.path, tmp_path / "copy", key)
    restore(tmp_path / "copy", tmp_path / "restored", key)
    db = Database(tmp_path / "restored")
    assert db.execute("SELECT sum(paused) FROM provider_accounts").fetchone()[0] == 2
    assert db.execute("SELECT original FROM snapshots").fetchone()[0] == raw
    db.close()


def test_menu_changes():
    assert menu_status(["a"], ["a"]) == "matched"
    assert menu_status(["a"], []) == "missing"
    assert menu_status(["a"], ["a", "b"]) == "changed"


def test_custom_source():
    from polygun_bridge.parsers.messages import parse_message

    assert (
        parse_message(
            '{"link":"https://polymarket.com/event/test"}', fmt="json:link"
        ).status
        == "accepted"
    )
    assert parse_message('{"link":"a","url":"b"}', fmt="json:link").status == "rejected"


def test_owner_binding(reg):
    with pytest.raises(PermissionError):
        boot(reg.db, 99)


def test_version_and_kind(reg):
    adapter = Synthetic("a")
    adapter.manifest.name = "changed"
    with pytest.raises(ValueError):
        Registry(reg.service).register(adapter)
    with pytest.raises(ValueError):
        save(reg.db, ("a", "1"), raw, "v1", expected="/balance")


def test_dedup_queue(reg):
    from polygun_bridge.queue.intake import Intake
    from polygun_bridge.sources.registry import SourceRegistry

    sources = SourceRegistry(reg.db)
    sources.add("-9", "public_channel", "sample")
    Intake(reg.db, sources).accept(
        source_telegram_id="-9",
        telegram_message_id=1,
        body="https://polymarket.com/event/test",
    )
    asyncio.run(reg.consult(1, "/markets 1"))
    with pytest.raises(sqlite3.IntegrityError):
        asyncio.run(reg.consult(1, "/markets 1"))
    reg.control(1, ["select", "b"])
    asyncio.run(reg.consult(1, "/markets 1"))
    assert reg.db.execute("SELECT COUNT(*) FROM consultations").fetchone()[0] == 2


def test_floor(reg):
    from polygun_bridge.queue.intake import Intake
    from polygun_bridge.sources.registry import SourceRegistry

    sources = SourceRegistry(reg.db)
    sources.add("-9", "public_channel", "sample")
    reg.slots["a"].adapter.manifest.minimum = "1.10"
    Intake(reg.db, sources).accept(
        source_telegram_id="-9",
        telegram_message_id=3,
        body="amount: 1\nhttps://polymarket.com/event/test",
    )
    with pytest.raises(ValueError):
        asyncio.run(reg.consult(1, "/markets 1"))
    reg.control(1, ["select", "b"])
    asyncio.run(reg.consult(1, "/markets 1"))


def test_stop_inflight(reg):
    async def simulate():
        reg.slots["a"].adapter.mode = "slow"
        task = asyncio.create_task(reg.consult(1, "/markets"))
        await asyncio.sleep(0)
        reg.control(1, ["off", "a"])
        with pytest.raises(asyncio.CancelledError):
            await task
        assert (
            reg.db.execute("SELECT state FROM consultations").fetchone()[0]
            == "suspended"
        )

    asyncio.run(simulate())


def test_restore_v2(tmp_path):
    from polygun_bridge.database.store import create_schema_reference

    path = tmp_path / "v2"
    path.touch(mode=0o600)
    with sqlite3.connect(path) as old:
        create_schema_reference(old, version=2)
        old.execute("INSERT INTO schema_migrations(version) VALUES(1),(2)")
        old.execute("INSERT INTO service_state(id,version,running) VALUES(1,'old',1)")
        old.execute(
            "INSERT INTO polygun_responses(kind,body) VALUES('sample','legacy')"
        )
    old.close()
    key = tmp_path / "key"
    main(["keygen", str(key)])
    backup(path, tmp_path / "copy", key)
    restore(tmp_path / "copy", tmp_path / "restored", key)
    db = Database(tmp_path / "restored")
    assert db.execute("SELECT body FROM polygun_responses").fetchone()[0] == "legacy"
    assert db.execute("SELECT max(version) FROM schema_migrations").fetchone()[0] == 4
    assert db.execute("SELECT paused FROM service_state").fetchone()[0] == 1
    db.close()


def test_issue20_dimensions():
    parsed = normalize(
        json.dumps(
            data
            | {
                "event_id": "e",
                "market_id": "m",
                "market_type": "Total Goals",
                "period": "full",
                "line": "2.500",
                "selection": {"label": "Over", "participant": "A", "outcome": "NO"},
            }
        )
    )
    assert parsed.event_id == "e" and parsed.market_id == "m"
    assert parsed.selection.label == "Over" and parsed.selection.outcome == "NO"
    assert parsed.selection.participant == "A"
    assert str(parsed.line) == "2.500" and parsed.period == "full"
    other = normalize(
        json.dumps(
            data
            | {
                "market_type": "temperature",
                "line": "-3.1",
                "selection": {"label": "below"},
            }
        )
    )
    assert other.sport is None and other.selection.outcome is None
    assert other.line == Decimal("-3.1")


@pytest.mark.parametrize("line", [1.5, "NaN", "1e-2", "2,50", True])
def test_bad_line(line):
    with pytest.raises(ValueError):
        normalize(json.dumps(data | {"line": line}))


def test_untrusted_or_unavailable_capability(reg):
    caps = reg.slots["a"].adapter.manifest.capabilities
    for name in ("withdraw", "transfer", "export", "seed", "buy", "sell"):
        caps[name] = Capability(state=State.YES, evidence=(Evidence.LIVE,))
    for state in (State.DOWN, State.UNKNOWN, State.NO):
        caps["markets"] = Capability(state=state, evidence=(Evidence.TEST,))
        assert not reg.actions()
    caps["markets"] = Capability(state=State.YES)
    assert not reg.actions()
    with pytest.raises(ValueError):
        reg.register(Synthetic("polycopy"))


def test_reboot_suspends_pending(reg):
    reg.db.execute(
        "INSERT INTO consultations(provider,account,action,state) VALUES ('a','1','/markets','pending')"
    )
    reg.db.commit()
    boot(reg.db, 1)
    assert (
        reg.db.execute("SELECT state FROM consultations").fetchone()[0] == "suspended"
    )


def test_recover_global_stop(reg):
    reg.db.execute(
        "INSERT INTO consultations(provider,account,action,state) VALUES ('b','1','/markets','pending')"
    )
    reg.db.commit()
    reg.service.emergency_stop(1, "stop")
    assert (
        reg.db.execute("SELECT state FROM consultations").fetchone()[0] == "suspended"
    )
    assert boot(reg.db, 1).service.status()["emergency_stop"]


def test_independent_configuration_and_start(reg, monkeypatch):
    from polygun_bridge.providers import FACTORIES

    class Factory(Synthetic):
        config_keys = ("SAMPLE_NAME",)

        def __init__(self, client, service, local):
            assert local == {"SAMPLE_NAME": "sample"}
            super().__init__("sample")

    class Slow(Factory):
        def __init__(self, *args):
            super().__init__(*args)
            self.manifest.id = "slow"

        async def connect(self):
            await asyncio.Event().wait()

    monkeypatch.setitem(FACTORIES, "sample", Factory)
    monkeypatch.setitem(FACTORIES, "slow", Slow)
    registry = configured(
        None,
        reg.service,
        {
            "BRIDGE_PROVIDERS": "sample,slow,polycopy,absent",
            "BRIDGE_TIMEOUT_SAMPLE": "2.5",
            "BRIDGE_TIMEOUT_SLOW": "10",
            "SAMPLE_NAME": "sample",
            "OTHER": "hidden",
        },
    )

    async def simulate():
        await asyncio.wait_for(registry.start(), 1)
        assert registry.actions() == {"/markets"}
        assert registry.unavailable == {"absent", "polycopy"}
        assert registry.slots["sample"].timeout == 2.5
        assert registry.slots["slow"].timeout == 10
        await registry.shutdown()
        assert registry.slots["slow"].connecting is None

    asyncio.run(simulate())


def test_aiogram_reconnect_and_keyboard(reg, monkeypatch):
    from datetime import UTC, datetime
    from unittest.mock import AsyncMock

    from aiogram.types import Chat, Message, Update, User

    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher
    from polygun_bridge.management_bot.commands import MENU, ManagementRouter

    async def simulate():
        router = ManagementRouter(reg.service)
        router.registry = reg
        bot, dp = build_dispatcher(router, "1:offline", reg)
        reply = AsyncMock()
        monkeypatch.setattr(Message, "answer", reply)

        async def send(text):
            msg = Message(
                message_id=7,
                date=datetime.now(UTC),
                chat=Chat(id=1, type="private"),
                from_user=User(id=1, is_bot=False, first_name="test"),
                text=text,
            )
            await dp.feed_update(
                bot, Update(update_id=reply.await_count + 1, message=msg)
            )
            return {
                MENU[b.text]
                for row in reply.await_args.kwargs["reply_markup"].keyboard
                for b in row
            }

        try:
            assert "/markets" not in await send("/providers off a")
            active = await send("/providers on a")
            assert "/markets" in active and "/orders" not in active
            await send("/providers select b")
            assert Registry(reg.service).selected == "b"
            await send("/capabilities")
            assert "NON SUPPORTATA" in reply.await_args.args[0]
            assert "/markets" not in await send("/stop")
        finally:
            await bot.session.close()

    asyncio.run(simulate())


def test_v3_schema_tampering_blocks_snapshot(reg, tmp_path):
    key = tmp_path / "key"
    main(["keygen", str(key)])
    reg.db.execute("DROP TRIGGER pause_audit")
    reg.db.commit()
    with pytest.raises(ValueError):
        backup(reg.db.path, tmp_path / "copy", key)
    assert not (tmp_path / "copy").exists()


def test_migration_rollback_on_collision(tmp_path):
    from polygun_bridge.database.store import create_schema_reference

    path = tmp_path / "v2"
    db = sqlite3.connect(path)
    create_schema_reference(db, version=2)
    db.executescript("""
    INSERT INTO schema_migrations(version) VALUES(1),(2);
    INSERT INTO service_state(id,version) VALUES(1,'old');
    CREATE TABLE consultations(old TEXT);
    INSERT INTO consultations VALUES('preserve');
    """)
    db.close()
    with pytest.raises(sqlite3.OperationalError):
        Database(path)
    db = sqlite3.connect(path)
    try:
        assert db.execute("SELECT old FROM consultations").fetchone() == ("preserve",)
        assert db.execute("SELECT MAX(version) FROM schema_migrations").fetchone() == (
            2,
        )
        assert not db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='provider_accounts'"
        ).fetchone()
    finally:
        db.close()


def test_mapping_revisions_and_scoped_history(reg):
    first = save(reg.db, ("a", "1"), raw, "v1")
    newer = Synthetic("a")
    newer.manifest.mapping = "v2"
    Registry(reg.service).register(newer)
    assert save(reg.db, ("a", "1"), raw, "v2") == first
    assert reg.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 2
    from polygun_bridge.management_bot.commands import ManagementRouter

    router = ManagementRouter(reg.service)
    router.registry = reg
    asyncio.run(reg.consult(1, "/markets"))
    assert "received" in router.handle(1, "/history")
    reg.control(1, ["select", "b"])
    assert "received" not in router.handle(1, "/history")
