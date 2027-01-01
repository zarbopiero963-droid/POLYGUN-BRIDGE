"""Offline regression checks for the SQLite input of encrypted backups."""

import os
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet
from telethon.sessions import SQLiteSession

from polygun_bridge.database.store import Database
from polygun_bridge.security import archive


@pytest.fixture
def files(tmp_path):
    source = tmp_path / "bridge.sqlite"
    Database(source).close()
    key = tmp_path / "archive.key"
    key.write_bytes(Fernet.generate_key())
    key.chmod(0o600)
    return source, tmp_path / "snapshot.sealed", key


def refuse(files, error=PermissionError):
    with pytest.raises(error):
        archive.backup(*files)
    assert not files[1].exists()


@pytest.mark.parametrize("suffix", ["", "-journal", "-wal", "-shm"])
@pytest.mark.parametrize(
    "kind",
    [
        "readable",
        "executable",
        "symlink",
        "dangling",
        "hardlink",
        "fifo",
        "directory",
        "foreign",
    ],
)
def test_unsafe_input_before_sqlite_open(files, monkeypatch, suffix, kind):
    source, _, _ = files
    path = Path(str(source) + suffix)
    if suffix:
        path.touch(mode=0o600)
    if kind == "readable":
        path.chmod(0o640)
    elif kind == "executable":
        path.chmod(0o700)
    elif kind in ("symlink", "dangling"):
        other = path.with_suffix(".other")
        path.rename(other)
        path.symlink_to(other if kind == "symlink" else path.parent / "missing")
    elif kind == "hardlink":
        (source.parent / "alias").hardlink_to(path)
    elif kind == "fifo":
        path.unlink()
        os.mkfifo(path, 0o600)
    elif kind == "directory":
        path.unlink()
        path.mkdir(mode=0o700)
    elif kind == "foreign":
        original = Path.lstat

        def wrong_uid(self):
            info = original(self)
            if self != path:
                return info
            values = list(info)
            values[4] += 1
            return os.stat_result(values)

        monkeypatch.setattr(Path, "lstat", wrong_uid)
    monkeypatch.setattr(
        sqlite3, "connect", lambda *a, **kw: pytest.fail("opened unsafe input")
    )
    refuse(files)


def test_refuse_shared_directory(files):
    files[0].parent.chmod(0o755)
    refuse(files)


def test_refuse_directory_alias(files):
    source, out, key = files
    link = source.parent / "alias"
    link.symlink_to(source.parent, target_is_directory=True)
    refuse((link / source.name, out, key))


@pytest.mark.parametrize("mode", ["original", "renamed", "mixed"])
def test_session_is_never_an_archive_source(files, mode):
    source, out, key = files
    original = source.parent / "owner.session"
    session = SQLiteSession(str(original))
    session.close()
    original.chmod(0o600)
    if mode == "original":
        source = original
    elif mode == "renamed":
        original.replace(source)
    else:
        original.replace(source)
        Database(source).close()
    refuse((source, out, key), PermissionError if mode == "original" else ValueError)
    with pytest.raises(ValueError):
        archive.config_snapshot(source, out, key)
    assert not out.exists()


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE unrelated(id INTEGER)",
        "ALTER TABLE sources ADD COLUMN extra TEXT",
        "DELETE FROM schema_migrations WHERE version=1",
        "UPDATE schema_migrations SET version=999 WHERE version=2",
        "DELETE FROM service_state",
        "INSERT INTO requests(message_id,state) VALUES(999,'queued')",
    ],
)
def test_unrecognized_or_inconsistent_bridge(files, sql):
    with sqlite3.connect(files[0]) as db:
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute(sql)
    db.close()
    refuse(files, ValueError)


def test_foreign_db_not_initialized_by_backup(files):
    source, _, _ = files
    source.unlink()
    source.touch(mode=0o600)
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE unrelated(value TEXT)")
    db.close()
    before = source.read_bytes()
    refuse(files, ValueError)
    assert before == source.read_bytes()


def test_refuse_replacement_during_backup(files, monkeypatch):
    source, _, _ = files
    validate = archive._validate_bridge

    def replace(db):
        validate(db)
        source.rename(source.with_suffix(".previous"))
        Database(source).close()

    monkeypatch.setattr(archive, "_validate_bridge", replace)
    refuse(files)


def test_wal_snapshot_is_self_contained(files):
    source, out, key = files
    db = Database(source)
    try:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        db.set_setting("sample", "committed-in-wal")
        assert Path(str(source) + "-wal").stat().st_size > 0
        archive.backup(source, out, key)
    finally:
        db.close()
    restored = source.parent / "restored.sqlite"
    archive.restore(out, restored, key)
    copy = Database(restored)
    try:
        assert copy.get_setting("sample") == "committed-in-wal"
        assert copy.integrity_ok()
    finally:
        copy.close()


def test_service_owner_exception_is_path_specific(files, monkeypatch):
    source, _, _ = files
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(
        archive.pwd, "getpwnam", lambda name: SimpleNamespace(pw_uid=123)
    )
    assert archive._source_owner(source) == 0
    assert archive._source_owner(archive._SERVICE_DB) == 123
    monkeypatch.setattr(archive.pwd, "getpwnam", lambda name: SimpleNamespace(pw_uid=0))
    with pytest.raises(PermissionError):
        archive._source_owner(archive._SERVICE_DB)
