"""Owner allow-list. Missing identity is a denial, never a pass."""

from __future__ import annotations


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
