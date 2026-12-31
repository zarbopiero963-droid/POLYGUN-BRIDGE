"""Authenticated local snapshots. Session files are never included."""

import os
import sqlite3
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

from ..database.store import SCHEMA_VERSION
from .access import secret_file_mode


def cipher(key):
    key = Path(key)
    if (
        key.is_symlink()
        or not key.is_file()
        or not secret_file_mode(key.stat().st_mode)
    ):
        raise PermissionError
    return Fernet(key.read_bytes().strip())


def backup(source, target, key):
    source = Path(source)
    if source.is_symlink() or not source.is_file():
        raise PermissionError
    with sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError
        data = cipher(key).encrypt(b"PGB1" + db.serialize())
    db.close()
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
    raw = cipher(key).decrypt(Path(source).read_bytes())
    if not raw.startswith(b"PGB1"):
        raise ValueError
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "snapshot"
        staged.touch(mode=0o600)
        staged.write_bytes(raw[4:])
        db = sqlite3.connect(staged)
        db.execute("PRAGMA foreign_keys=ON")
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            if (
                db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
                or db.execute("PRAGMA foreign_key_check").fetchone()
            ):
                raise ValueError
            version = db.execute(
                "SELECT max(version) FROM schema_migrations"
            ).fetchone()[0]
            if version == 2:
                from ..database.v3 import SQL

                db.executescript(SQL)
            if version in (2, 3):
                from ..database.v4 import SQL as migration_four

                db.executescript(migration_four)
            elif version != SCHEMA_VERSION:
                raise ValueError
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
            db.execute(
                "UPDATE consultations SET state='suspended' WHERE state='pending'"
            )
            db.execute("UPDATE provider_accounts SET paused=1")
            db.commit()
        finally:
            db.close()
        if replace:
            os.replace(staged, target)
        else:
            os.link(staged, target)


def config_snapshot(source, target, key, *, restore_config=False):
    """Separate authenticated format for the root-owned environment file."""
    source = Path(source)
    if source.is_symlink() or not secret_file_mode(source.stat().st_mode):
        raise PermissionError
    f = cipher(key)
    data = source.read_bytes()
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
