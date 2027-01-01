"""Installation-local observation keys. Never part of a SQLite snapshot."""

import hmac
import json
import os
import secrets
import stat

from .access import read_private


def observation_key(directory, scope):
    directory = directory.absolute()
    info = directory.lstat()
    if (
        directory.resolve() != directory
        or not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_mode & 0o7077
    ):
        raise PermissionError("unsafe catalog directory")
    path = directory / "catalog.key"
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "wb") as stream:
            stream.write(secrets.token_bytes(32))
            stream.flush()
            os.fsync(stream.fileno())
    key = read_private(path)
    if len(key) != 32:
        raise PermissionError("invalid catalog key")
    context = json.dumps(["catalog-v1", *scope]).encode()
    return hmac.digest(key, context, "sha256")


def tag(key, purpose, value):
    data = value if isinstance(value, bytes) else json.dumps(value).encode()
    return "h1:" + hmac.digest(key, purpose + b"\0" + data, "sha256").hex()
