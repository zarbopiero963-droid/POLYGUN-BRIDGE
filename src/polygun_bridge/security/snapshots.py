"""Service-owned copies, separate from root archives. Never replace the live DB."""

import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from cryptography.fernet import Fernet

from .archive import backup, restore


def paths(db):
    parent = Path(db).absolute().parent
    folder = parent / "snapshots"
    for path in (parent, folder):
        if path == folder:
            path.mkdir(mode=0o700, exist_ok=True)
        s = path.lstat()
        if (
            path.is_symlink()
            or not path.is_dir()
            or s.st_uid != os.geteuid()
            or s.st_mode & 0o077
        ):
            raise PermissionError
    return folder, parent / "snapshots.key"


def listing(db):
    folder, _ = paths(db)
    return sorted(
        (
            p.name
            for p in folder.iterdir()
            if re.fullmatch(r"[0-9]{20}\.sealed", p.name)
            and not p.is_symlink()
            and p.is_file()
        ),
        reverse=True,
    )


def create(db):
    folder, key = paths(db)
    if not key.exists():
        if listing(db):
            raise PermissionError
        with os.fdopen(
            os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
        ) as out:
            out.write(Fernet.generate_key())
            out.flush()
            os.fsync(out.fileno())
    name = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f") + ".sealed"
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        target = Path(temp) / name
        backup(db, target, key)
        os.link(target, folder / name)
    return name


def stage(db, name):
    folder, key = paths(db)
    if name not in listing(db):
        raise ValueError
    target = Path(tempfile.mkdtemp(dir=folder, prefix="restore-")) / "bridge.db"
    restore(folder / name, target, key)
    return target.parent.name
