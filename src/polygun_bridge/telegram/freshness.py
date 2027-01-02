"""Age of the original Telegram message, independent of the last edit."""

from datetime import UTC, datetime, timedelta

from ..models import Freshness

RECENT = timedelta(seconds=60)
HISTORY = timedelta(minutes=15)


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("missing timezone or timestamp")
    return value.astimezone(UTC)


def classify(message, *, now=None):
    try:
        current = datetime.now(UTC) if now is None else _utc(now)
        sent = _utc(getattr(message, "date", None))
        edited = getattr(message, "edit_date", None)
        last = sent if edited is None else _utc(edited)
    except (ValueError, TypeError, OverflowError):
        return Freshness.UNVERIFIABLE
    if not datetime(2013, 8, 14, tzinfo=UTC) <= sent <= last <= current:
        return Freshness.UNVERIFIABLE
    # An edit can change the keyboard alone. Never renew a balance on that basis.
    age = current - sent
    if age <= RECENT:
        return Freshness.RECENT
    if age <= HISTORY:
        return Freshness.HISTORICAL
    return Freshness.EXPIRED
