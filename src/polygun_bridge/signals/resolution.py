"""Read-only signal review against the selected adapter's verified snapshot set."""

import json
from datetime import UTC, datetime
from decimal import Decimal

from ..mapping import normalize
from ..sources.profiles import allowed_scope
from .contract import MARKETS, Signal


def resolve(signal, records, now, reviewed, *, identity=None):
    """Review covers the complete market type, event availability and settlement rules."""
    if now >= signal.expires:
        return "stale"
    matches = []
    for m in records:
        if m.kind != "market" or str(m.url) != signal.url:
            continue
        if signal.market and signal.market != m.market_type:
            continue
        if any(
            value is not None and value != actual
            for value, actual in (
                (signal.event, m.event_id),
                (signal.sport, m.sport),
                (signal.competition, m.competition),
            )
        ):
            continue
        if signal.line != m.line or signal.selection != m.selection:
            continue
        if signal.period is not None and signal.period != m.period:
            continue
        matches.append(m)
    if len(matches) != 1:
        return "ambiguous" if matches else "unverified_market"
    m = matches[0]
    if (
        m.market_type not in reviewed
        or m.market_type not in MARKETS
        or (not signal.market and signal.selection.label not in MARKETS[m.market_type])
        or not m.market_id
        or not m.event_id
        or m.period != signal.period
        or m.status != "open"
        or not 0 <= (now - m.updated_at).total_seconds() <= 60
        or not m.outcomes
        or m.outcomes.count(signal.selection.outcome) != 1
    ):
        return "unverified_market"
    if signal.amount is not None and (
        m.currency != "USD" or m.minimum is not None and signal.amount < m.minimum
    ):
        return "amount_conflict"
    quote = m.yes if signal.selection.outcome == "YES" else m.no
    if (
        signal.price is not None
        and quote != signal.price
        or signal.max_price is not None
        and (quote is None or quote > signal.max_price)
    ):
        return "price_conflict"
    if identity is not None:
        identity.update(
            event_id=m.event_id, market_id=m.market_id, market=m.market_type
        )
    return "matched"


def review(registry, signal, now, identity):
    if not registry or "/markets" not in registry.actions():
        return "unverified_market"
    key = registry.selected
    adapter = registry.slots[key].adapter
    manifest = adapter.manifest
    reviewed = getattr(adapter, "verified_signal_markets", frozenset())
    if (
        signal.amount is not None
        and manifest.minimum
        and signal.amount < Decimal(manifest.minimum)
    ):
        return "amount_conflict"
    if not reviewed:
        return "unverified_market"
    rows = registry.db.execute(
        """WITH current AS (
        SELECT original, row_number() OVER (PARTITION BY uid ORDER BY revision DESC) n
        FROM snapshots WHERE provider=? AND account=? AND mapping=? AND kind='market')
        SELECT original FROM current WHERE n=1 AND json_extract(original,'$.url')=?""",
        (*registry.scope(key), manifest.mapping, signal.url),
    )
    return resolve(
        signal, (normalize(row[0]) for row in rows), now, reviewed, identity=identity
    )


def summary(router, args):
    if not args:
        rows = router.db.execute(
            """SELECT id,state,reason FROM requests ORDER BY id DESC LIMIT 20"""
        )
        return "Usa /signal ID\n" + "\n".join(f"{r[0]} · {r[1]} · {r[2]}" for r in rows)
    (ident,) = args
    if not ident.isascii() or not ident.isdecimal() or len(ident) > 18:
        raise ValueError
    row = router.db.execute(
        """SELECT r.reason,e.payload_json,s.enabled,s.id FROM requests r
        JOIN messages m ON m.id=r.message_id JOIN sources s ON s.id=m.source_id
        JOIN extracted e ON e.message_id=m.id WHERE r.id=?""",
        (int(ident),),
    ).fetchone()
    if not row or not row[2]:
        raise ValueError
    if row[0] != "unverified_market":
        return f"Richiesta {ident} · {row[0]}"
    values = json.loads(row[1])
    scope = (
        router.registry.scope(router.registry.selected)
        if router.registry
        else (None, None)
    )
    if not allowed_scope(router.db, row[3], values, scope):
        return "Provider o account diverso da quello associato"
    values.pop("binding", None)
    signal = Signal.model_validate_json(json.dumps(values))
    now = datetime.now(UTC)
    identity = {}
    reason = (
        "stale"
        if now >= signal.expires
        else review(router.registry, signal, now, identity)
    )
    values.update(values.pop("selection"))
    if router.registry:
        values["provider"] = router.registry.selected
    values.update(identity)
    if "amount" in values:
        values["amount"] += " USD"
    with router.db._conn:
        router.db.execute(
            "INSERT INTO events(level,code,detail) VALUES('info','signal_review',?)",
            (f"{ident}/{reason}",),
        )
    return "\n".join(
        [
            f"Segnale {ident} · {reason} · solo informativo, nessun ordine",
            *(f"{key} = {value}" for key, value in values.items()),
        ]
    )
