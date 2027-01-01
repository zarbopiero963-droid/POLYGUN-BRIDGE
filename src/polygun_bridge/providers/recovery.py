"""Failure policy for adapter connections. Never replay a provider read."""

import math
import ssl
import time
from enum import StrEnum

from telethon import errors


class Failure(StrEnum):
    AUTH = "auth"
    PERMANENT = "permanent"
    TEMPORARY = "temporary"
    UNKNOWN = "unknown"


def classify(exc):
    if isinstance(
        exc,
        (
            PermissionError,
            errors.UnauthorizedError,
            errors.AuthKeyError,
            errors.AuthKeyNotFound,
            errors.ForbiddenError,
        ),
    ):
        return Failure.AUTH
    if isinstance(
        exc,
        (
            ssl.SSLCertVerificationError,
            FileNotFoundError,
            ValueError,
            TypeError,
            NotImplementedError,
            errors.BadRequestError,
        ),
    ):
        return Failure.PERMANENT
    if isinstance(
        exc,
        (
            OSError,
            EOFError,
            errors.ServerError,
            errors.TimedOutError,
            errors.FloodError,
            errors.InvalidDCError,
        ),
    ):
        return Failure.TEMPORARY
    return Failure.UNKNOWN


def deadline(value):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError("invalid wait deadline")
    return result


def mandatory_until(db, slot, account, exc=None):
    """Use the longest live deadline, even if a restarted adapter forgets it."""
    key = f"mandatory_wait/{slot.adapter.manifest.id}/{account}"
    now = time.time()
    stored = deadline(db.get_setting(key, "0"))
    if isinstance(exc, errors.FloodError):
        delay = getattr(exc, "seconds", 0)
    else:
        delay = getattr(exc, "retry_after", 0)
    if delay:
        slot.mandatory = max(slot.mandatory, now + deadline(delay))
    # Persist a server rejection even if the adapter cannot supply its own clock.
    slot.mandatory = max(slot.mandatory, stored)
    if slot.mandatory > stored and slot.mandatory > now:
        stored = slot.mandatory
        db.set_setting(key, str(stored))
    reported = deadline(getattr(slot.adapter, "retry_at", lambda: 0)())
    limit = max(slot.mandatory, reported)
    if limit <= now:
        slot.mandatory = 0
        return 0
    slot.mandatory = limit
    if limit > stored:
        db.set_setting(key, str(limit))
    return limit
