"""Update plan with rollback. Does not pull from the network."""

from __future__ import annotations

import shutil
from pathlib import Path


class UpdateError(RuntimeError):
    pass


def apply_with_rollback(data_file: Path, backup_file: Path, mutate) -> str:
    if not data_file.exists():
        raise UpdateError("missing data file")
    shutil.copy2(data_file, backup_file)
    try:
        mutate(data_file)
    except Exception as exc:
        shutil.copy2(backup_file, data_file)
        raise UpdateError(f"rolled_back: {exc}") from exc
    return "applied"
