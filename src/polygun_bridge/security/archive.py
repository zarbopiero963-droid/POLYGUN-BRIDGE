"""Authenticated local snapshots. Session files are never included."""

import os
import pwd
import sqlite3
import stat
import tempfile
from contextlib import closing
from pathlib import Path

from cryptography.fernet import Fernet

from ..database.store import SCHEMA_VERSION, create_schema_reference, migrate_providers
from ..database.v5 import retire_unkeyed
from .access import read_private, require_private_file


def cipher(key):
    return Fernet(read_private(key).strip())


_SERVICE_DB = Path("/var/lib/polygun-bridge/bridge.sqlite")
_SIDECARS = ("-journal", "-wal", "-shm")


def _source_owner(source):
    uid = os.geteuid()
    if uid == 0 and source == _SERVICE_DB:
        # The installed root timer holds the key. Only the dedicated service
        # account is allowed to own the live database at this exact path.
        try:
            uid = pwd.getpwnam("polygun").pw_uid
        except KeyError as exc:
            raise PermissionError("missing service account") from exc
        if not uid:
            raise PermissionError("invalid service account")
    return uid


def _check_paths(source, owner):
    if source.resolve() != source or ".session" in source.name.casefold():
        raise PermissionError("unsafe database path")
    directory = source.parent.lstat()
    if (
        not stat.S_ISDIR(directory.st_mode)
        or directory.st_uid != owner
        or directory.st_mode & 0o7077
    ):
        raise PermissionError("unsafe database directory")
    identities = {"directory": (directory.st_dev, directory.st_ino)}
    for suffix in ("", *_SIDECARS):
        try:
            info = Path(str(source) + suffix).lstat()
        except FileNotFoundError:
            if suffix:
                continue
            raise PermissionError("missing database") from None
        require_private_file(info, owner=owner)
        identities[suffix] = (info.st_dev, info.st_ino)
    return identities


def _schema(db):
    return db.execute(
        """SELECT type,name,tbl_name,sql FROM sqlite_schema
           WHERE name NOT IN ('sqlite_stat1','sqlite_stat4')
           ORDER BY type,name"""
    ).fetchall()


def _validate_bridge(db):
    # Reject foreign tables even if someone ran init-db on a Telethon session.
    schema = _schema(db)
    if not any(row[:2] == ("table", "schema_migrations") for row in schema):
        raise ValueError("missing migration history")
    versions = db.execute(
        "SELECT version FROM schema_migrations ORDER BY version"
    ).fetchall()
    version = len(versions)
    if version not in (2, 3, 4, SCHEMA_VERSION) or versions != [
        (i,) for i in range(1, version + 1)
    ]:
        raise ValueError("invalid bridge migration history")
    with closing(sqlite3.connect(":memory:")) as reference:
        create_schema_reference(reference, version)
        if schema != _schema(reference):
            raise ValueError("unexpected bridge schema")
    if db.execute("SELECT id FROM service_state").fetchall() != [(1,)]:
        raise ValueError("missing bridge state")
    if (
        db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
        or db.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise ValueError("inconsistent bridge database")
    return version


def backup(source, target, key):
    source = Path(source).absolute()
    owner = _source_owner(source)
    before = _check_paths(source, owner)
    f = cipher(key)
    with (
        closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db,
        closing(sqlite3.connect(":memory:")) as snapshot,
    ):
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        _validate_bridge(db)
        if _check_paths(source, owner) != before:
            raise PermissionError("database files changed")
        db.backup(snapshot)
        if _check_paths(source, owner) != before:
            raise PermissionError("database files changed")
        # Never archive raw sidecars, freelist pages or a WAL-dependent image.
        snapshot.execute("PRAGMA trusted_schema=OFF")
        snapshot.execute("PRAGMA temp_store=MEMORY")
        if _validate_bridge(snapshot) >= 5:
            with snapshot:
                retire_unkeyed(snapshot)
        snapshot.execute("VACUUM")
        _validate_bridge(snapshot)
        data = f.encrypt(b"PGB1" + snapshot.serialize())
    with os.fdopen(
        os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
    ) as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def restore(source, target, key, replace=False):
    target = Path(target)
    if target.is_symlink() or any(
        Path(str(target) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")
    ):
        raise PermissionError
    raw = cipher(key).decrypt(read_private(source))
    if not raw.startswith(b"PGB1"):
        raise ValueError
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "snapshot"
        staged.touch(mode=0o600)
        staged.write_bytes(raw[4:])
        db = sqlite3.connect(staged)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA foreign_keys=ON")
            version = _validate_bridge(db)
            if version < SCHEMA_VERSION:
                migrate_providers(db, version)
                _validate_bridge(db)
            retire_unkeyed(db)
            db.execute(
                "UPDATE consultations SET state='suspended' WHERE state='pending'"
            )
            db.execute("UPDATE provider_accounts SET paused=1")
            db.execute(
                "UPDATE requests SET state='suspended' WHERE state IN ('queued','uncertain','in_progress')"
            )
            if (
                db.execute(
                    "UPDATE service_state SET running=0,paused=1 WHERE id=1"
                ).rowcount
                != 1
            ):
                raise ValueError
            db.commit()
        finally:
            db.close()
        if replace:
            os.replace(staged, target)
        else:
            os.link(staged, target)


def config_snapshot(source, target, key, *, restore_config=False):
    """Separate authenticated format for the root-owned environment file."""
    f = cipher(key)
    data = read_private(source)
    if not restore_config and (
        ".session" in Path(source).name.casefold() or b"\0" in data
    ):
        raise ValueError("configuration must be a text file, not a SQLite session")
    if restore_config:
        raw = f.decrypt(data)
        if not raw.startswith(b"ENV1"):
            raise ValueError
        data = raw[4:]
    else:
        data = f.encrypt(b"ENV1" + data)
    with os.fdopen(
        os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
    ) as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def verify_roundtrip(source):
    """Owner diagnostic on a disposable snapshot, never replace the running DB."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        key = root / "ephemeral.key"
        key.touch(mode=0o600, exist_ok=False)
        key.write_bytes(Fernet.generate_key())
        backup(source, root / "db.sealed", key)
        restore(root / "db.sealed", root / "restored", key)
        with closing(sqlite3.connect(root / "restored")) as copy:
            _validate_bridge(copy)
            if copy.execute("SELECT running,paused FROM service_state").fetchall() != [
                (0, 1)
            ]:
                raise ValueError
