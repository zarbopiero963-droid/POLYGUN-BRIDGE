import asyncio, json, sqlite3
from decimal import Decimal
import pytest
from polygun_bridge.providers.base import Manifest, Capability, State, Evidence, Result
from polygun_bridge.providers.registry import Registry
from polygun_bridge.providers import configured
from polygun_bridge.runtime import boot
from polygun_bridge.database.store import Database
from polygun_bridge.mapping import normalize, save, menu_status
from polygun_bridge.security.archive import backup, restore
from polygun_bridge.cli import main

data = dict(
    kind="market",
    original_id="same",
    updated_at="2026-01-01T10:00:00Z",
    url="https://example.org/a",
    yes="0.123456789012345678901234567890123456789000",
)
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
        pass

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
            dict(
                kind=kind,
                original_id="x",
                updated_at=data["updated_at"],
                status=status,
                balance="2.00",
                currency="USD",
                pnl="-0.50",
            )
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
    from polygun_bridge.database.store import _SCHEMA

    path = tmp_path / "v2"
    with sqlite3.connect(path) as old:
        old.executescript(_SCHEMA)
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
