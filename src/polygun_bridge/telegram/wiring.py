from __future__ import annotations

import os
from pathlib import Path


def assert_session_private(path: str) -> None:
    file = Path(path)
    if not file.exists():
        return
    mode = file.stat().st_mode & 0o077
    if mode != 0:
        raise PermissionError("session file is readable by group or others")


def network_allowed() -> bool:
    return os.environ.get("POLYGUN_ENABLE_NETWORK") == "1"
