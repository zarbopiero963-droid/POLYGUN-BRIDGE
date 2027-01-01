import json
from datetime import UTC
from types import MappingProxyType
from uuid import NAMESPACE_URL, uuid5

from pydantic import TypeAdapter

from .models import AccountRecord, Market, MarketList, Statement, UnassignedQuote
from .parsers.messages import unique

# Shared read-only contract. A provider cannot introduce arbitrary bot commands.
READ_KINDS = MappingProxyType(
    {
        "/markets": ("market", "event", "market_list"),
        "/balance": ("balance",),
        "/portfolio": ("position", "history", "portfolio_summary"),
        "/orders": ("order", "orders_summary"),
    }
)

schema = TypeAdapter(Market | AccountRecord | Statement | MarketList | UnassignedQuote)


def normalize(raw: str):
    # Reject duplicate keys and JSON floats before conversion.
    def reject(_):
        raise ValueError("non-string decimal")

    data = json.loads(
        raw, object_pairs_hook=unique, parse_float=reject, parse_constant=reject
    )
    return schema.validate_json(json.dumps(data))


def uid(provider, account, kind, original_id):
    return str(uuid5(NAMESPACE_URL, json.dumps([provider, account, kind, original_id])))


def menu_status(expected, labels):
    if not labels:
        return "missing"
    if len(set(labels)) != len(labels) or set(expected) != set(labels):
        return "changed"
    return "matched"


def save(db, scope, raw, version, expected=None):
    record = normalize(raw)
    if isinstance(record, UnassignedQuote):
        raise TypeError("unassigned quote cannot be recorded")
    if expected and record.kind not in READ_KINDS.get(expected, ()):
        raise ValueError("unexpected record kind")
    key = uid(*scope, record.kind, record.original_id)
    with db._conn:
        db.execute(
            """INSERT INTO snapshots(uid,provider,account,kind,original_id,revision,mapping,original,normalized)
        VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(uid,revision,mapping) DO NOTHING""",
            (
                key,
                *scope,
                record.kind,
                record.original_id,
                record.updated_at.astimezone(UTC).isoformat(),
                version,
                raw,
                record.model_dump_json(),
            ),
        )
        prior = db.execute(
            "SELECT original FROM snapshots WHERE uid=? AND revision=? AND mapping=?",
            (key, record.updated_at.astimezone(UTC).isoformat(), version),
        ).fetchone()
        if prior[0] != raw:
            raise ValueError("conflicting snapshot")
    return key
