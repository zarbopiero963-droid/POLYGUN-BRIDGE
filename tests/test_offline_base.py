"""Public contracts of the offline base, without a Telegram connection."""

import importlib
import pkgutil
import sqlite3
from decimal import Decimal

import pytest

import polygun_bridge
from polygun_bridge.core.service import BridgeService
from polygun_bridge.database.store import Database
from polygun_bridge.management_bot.commands import ManagementRouter
from polygun_bridge.monitoring.host import reconnect_delay, snapshot
from polygun_bridge.parsers.messages import parse_message, valid_market
from polygun_bridge.polygun.fees import support_fee
from polygun_bridge.queue.intake import Intake
from polygun_bridge.security.archive import backup, restore
from polygun_bridge.sources.registry import SourceRegistry
from polygun_bridge.telegram.wiring import assert_session_private

URL = "https://polymarket.com/event/test"


@pytest.fixture
def db(tmp_path):
    base = Database(tmp_path / "bridge.sqlite")
    yield base
    base.close()


def test_import_entire_package():
    import aiogram
    import telethon

    assert aiogram.__version__.startswith("3.")
    assert telethon.__version__.startswith("1.")
    modules = {
        item.name
        for item in pkgutil.walk_packages(polygun_bridge.__path__, "polygun_bridge.")
    }
    assert {
        "polygun_bridge.parsers.messages",
        "polygun_bridge.management_bot.commands",
    } <= modules
    for name in sorted(modules):
        importlib.import_module(name)


@pytest.mark.parametrize(
    "bad",
    [
        "http://polymarket.com/event/a",
        "https://polymarket.com.invalid/event/a",
        "https://polymarket.com@invalid.test/event/a",
        "https://invalid.test/polymarket.com",
        "https://polymarket.com:123/event/a",
        "https://polymarket.com/event/../x",
        "https://polymarket.com/event/a?url=evil",
        "https://polymarket.com/event/a#test",
    ],
)
def test_url(bad):
    assert not valid_market(bad)
    assert parse_message(bad).status != "accepted"


@pytest.mark.parametrize(
    "payload",
    [
        '{"url":"' + URL + '","url":"' + URL + '"}',
        URL + "\n" + URL,
        '{"url":false}',
        "[]",
    ],
)
def test_ambiguous(payload):
    assert parse_message(payload).status != "accepted"


def accept(intake, mid=1, text=URL):
    return intake.accept(source_telegram_id="-42", telegram_message_id=mid, body=text)


def test_persistent_source_queue(db):
    sources = SourceRegistry(db)
    intake = Intake(db, sources)
    assert accept(intake)["state"] == "rejected"
    sources.add("-42", "public_channel", "demo")
    svc = BridgeService(db, 7)
    svc.pause(7)
    assert accept(intake)["state"] == "rejected"
    svc.resume(7)
    assert accept(intake)["state"] == "queued"
    reopened = Database(db.path)
    try:
        again = Intake(reopened, SourceRegistry(reopened))
        assert accept(again, 1, URL + "-edit")["state"] == "duplicate"
        assert accept(again, 2)["state"] == "duplicate"
        assert reopened.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 1
    finally:
        reopened.close()
    sources.remove("-42")
    assert not sources.is_authorized("-42")
    assert db.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 1


def test_atomic_rollback(db):
    sources = SourceRegistry(db)
    sources.add("-42", "private_group", "demo")
    BridgeService(db, 7).resume(7)
    db.execute(
        "CREATE TRIGGER fail_queue BEFORE INSERT ON requests BEGIN SELECT RAISE(ABORT,'test'); END"
    )
    with pytest.raises(sqlite3.IntegrityError):
        accept(Intake(db, sources))
    for table in ("duplicates", "messages", "requests", "extracted"):
        assert not db.execute("SELECT 1 FROM " + table).fetchone()


def test_router_persistence(db):
    svc = BridgeService(db, 7)
    router = ManagementRouter(svc)
    with pytest.raises(PermissionError):
        router.handle(8, "/resume")
    router.handle(7, "/resume")
    router.handle(7, "/notify timeout off")
    router.handle(7, "/emergency")
    reopened = Database(db.path)
    try:
        service = BridgeService(reopened, 7)
        assert not ManagementRouter(service).prefs.enabled("timeout")
        assert service.status()["emergency_stop"]
        with pytest.raises(PermissionError):
            service.resume(7)
        service.clear_emergency(7)
        assert service.status()["paused"]
    finally:
        reopened.close()


def test_backup_restore(db, tmp_path):
    from cryptography.fernet import Fernet, InvalidToken

    key = tmp_path / "local.key"
    key.write_bytes(Fernet.generate_key())
    key.chmod(0o600)
    db.set_setting("sample", "public-test-record")
    BridgeService(db, 7).resume(7)
    archive = tmp_path / "copy.sealed"
    target = tmp_path / "restored.sqlite"
    backup(db.path, archive, key)
    assert archive.stat().st_mode & 0o777 == 0o600
    assert b"public-test-record" not in archive.read_bytes()
    restore(archive, target, key)
    recovered = Database(target)
    try:
        assert recovered.integrity_ok()
        assert recovered.get_setting("sample") == "public-test-record"
        assert BridgeService(recovered, 7).status()["paused"]
    finally:
        recovered.close()
    before = target.read_bytes()
    archive.write_bytes(archive.read_bytes()[:20])
    with pytest.raises(InvalidToken):
        restore(archive, target, key, replace=True)
    assert before == target.read_bytes()


def test_session_modes(tmp_path):
    f = tmp_path / "offline.session"
    f.touch(mode=0o600)
    assert_session_private(str(f))
    f.chmod(0o644)
    with pytest.raises(PermissionError):
        assert_session_private(str(f))
    link = tmp_path / "link"
    link.symlink_to(tmp_path / "absent")
    with pytest.raises(PermissionError):
        assert_session_private(str(link))


def test_linux_and_backoff():
    assert snapshot().disk_total_bytes > 0
    assert reconnect_delay(1, 90) >= 90
    with pytest.raises(RuntimeError):
        reconnect_delay(7)


@pytest.mark.parametrize(
    "price,buy,expected",
    [("0.90", True, "0.011"), ("0.91", True, "0.0055"), ("0.91", False, "0.011")],
)
def test_fee_precision(price, buy, expected):
    assert support_fee(Decimal("1.10"), Decimal(price), buy=buy) == Decimal(expected)


def test_release_failure_recovers_previous_db(db, tmp_path):
    from cryptography.fernet import Fernet

    from polygun_bridge.core.updates import apply_with_rollback

    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    link = tmp_path / "current"
    link.symlink_to(old)
    key = tmp_path / "archive.key"
    key.write_bytes(Fernet.generate_key())
    key.chmod(0o600)
    db.set_setting("release", "previous")
    db.close()

    def fail():
        assert link.resolve() == new
        changed = Database(db.path)
        changed.set_setting("release", "failed")
        changed.close()
        raise RuntimeError("unhealthy")

    with pytest.raises(RuntimeError, match="unhealthy"):
        apply_with_rollback(link, new, db.path, tmp_path / "db.sealed", key, fail)
    assert link.resolve() == old
    recovered = Database(db.path)
    try:
        assert recovered.get_setting("release") == "previous"
        assert BridgeService(recovered, 1).status()["paused"]
    finally:
        recovered.close()


def test_v1_migration_preserves_sources(tmp_path):
    from polygun_bridge.database.store import SCHEMA_VERSION

    path = tmp_path / "v1.sqlite"
    import sqlite3

    from polygun_bridge.database.store import _SCHEMA

    db = sqlite3.connect(path)
    db.executescript(_SCHEMA)
    db.execute("INSERT INTO schema_migrations(version) VALUES(1)")
    db.execute("INSERT INTO service_state(id,version) VALUES(1,'old')")
    db.execute(
        "INSERT INTO sources(telegram_id,kind,name) VALUES('-55','public_group','example')"
    )
    db.commit()
    db.close()
    migrated = Database(path)
    try:
        assert (
            migrated.execute("SELECT max(version) FROM schema_migrations").fetchone()[0]
            == SCHEMA_VERSION
        )
        assert SourceRegistry(migrated).is_authorized("-55")
    finally:
        migrated.close()
