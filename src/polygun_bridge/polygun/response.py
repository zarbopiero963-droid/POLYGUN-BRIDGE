"""Conservative extraction from documented, explicitly labelled fields only."""

import json
import re
from datetime import datetime
from decimal import Decimal

from ..mapping import normalize
from ..parsers.messages import valid_market
from ..security.inline import prohibited, sensitive

LABELS = {
    "balance": {"Tradable Balance": "balance", "Current Trading Balance": "balance"},
    "portfolio": {
        "Total Volume": "total_volume",
        "Total PnL": "total_pnl",
        "Positions Value": "positions_value",
    },
    "orders": {"Open Limit Orders": "locked"},
    "markets": {"YES": "yes", "NO": "no", "Liquidity": "liquidity", "Volume": "volume"},
}
KINDS = {
    "balance": "balance",
    "portfolio": "portfolio_summary",
    "orders": "orders_summary",
    "markets": "unassigned_quote",
}
NUMBER = re.compile(r"(-?)(\$?)([0-9]+(?:\.[0-9]+)?)(?:\s*(USD|¢))?")


def market_links(message):
    links = set(re.findall(r"https://[^\s]+", message.raw_text or ""))
    links.update(
        getattr(entity, "url", None)
        for entity in getattr(message, "entities", None) or []
    )
    links.update(
        getattr(button, "url", None)
        for row in getattr(message, "buttons", None) or []
        for button in row
    )
    return sorted(
        link
        for link in links
        if valid_market(link) and not prohibited(link) and not sensitive(link)
    )


def extract(action, message, url=None):
    text = message.raw_text
    timestamp = getattr(message, "edit_date", None) or getattr(message, "date", None)
    if not text or not isinstance(timestamp, datetime) or not timestamp.tzinfo:
        return None
    fields = {}
    originals = {}
    if action == "markets":
        links = market_links(message)
        if url is None:
            if not links:
                return None
            if len(links) > 100:
                return None
            return json.dumps(
                {
                    "kind": "market_list",
                    "original_id": str(message.id),
                    "updated_at": timestamp.isoformat(),
                    "urls": links,
                }
            )
        if links and links != [url]:
            return None
    for line in text.splitlines():
        label, sep, value = line.strip().partition(":")
        field = LABELS[action].get(label.strip())
        if not field:
            continue
        match = NUMBER.fullmatch(value.strip())
        if not sep or not match or field in fields:
            return None
        sign, dollar, number, unit = match.groups()
        if unit == "¢":
            if dollar or field not in ("yes", "no"):
                return None
            number = format(Decimal(number + "E-2"), "f")
        elif not dollar and unit != "USD":
            return None
        originals[field] = value.strip()
        fields[field] = sign + number
    if not fields:
        return None
    # The URL is the request context, never evidence of a particular selection.
    if action == "markets" and not valid_market(url):
        return None
    payload = json.dumps(
        dict(
            kind=KINDS[action],
            original_id=str(message.id),
            updated_at=timestamp.isoformat(),
            currency="USD",
            quoted_values=originals,
            **fields,
        )
    )
    normalize(payload)
    return payload
