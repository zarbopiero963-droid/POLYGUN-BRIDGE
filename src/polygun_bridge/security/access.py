"""Owner allow-list. Missing identity is a denial, never a pass."""

from __future__ import annotations

import os
import stat
from pathlib import Path


class AccessDenied(PermissionError):
    pass


def assert_owner(actor_id: int | None, owner_id: int | None) -> None:
    if (
        type(actor_id) is not int
        or type(owner_id) is not int
        or owner_id <= 0
        or actor_id != owner_id
    ):
        raise AccessDenied("unauthorized")


def secret_file_mode(mode: int) -> bool:
    """True only for owner read/write (0o600) or stricter."""
    return (mode & 0o7177) == 0


def require_private_file(info: os.stat_result, *, owner: int | None = None) -> None:
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != (os.geteuid() if owner is None else owner)
        or info.st_nlink != 1
        or not secret_file_mode(info.st_mode)
    ):
        raise PermissionError("unsafe private file")


def read_private(path: str | Path) -> bytes:
    """Check the actual open descriptor. Refuse links and non-regular files."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY)
    except OSError as exc:
        raise PermissionError("cannot open private file") from exc
    try:
        require_private_file(os.fstat(fd))
        with os.fdopen(fd, "rb", closefd=False) as handle:
            return handle.read()
    finally:
        os.close(fd)


def assert_session_private(path: str) -> None:
    """The service account must control the SQLite session and its sidecars."""
    file = Path(path)
    parent = file.parent.lstat()
    if (
        not stat.S_ISDIR(parent.st_mode)
        or parent.st_uid != os.geteuid()
        or parent.st_mode & 0o7077
    ):
        raise PermissionError("unsafe session directory")
    for suffix in ("", "-journal", "-wal", "-shm"):
        try:
            info = Path(str(file) + suffix).lstat()
        except FileNotFoundError:
            continue
        require_private_file(info)
