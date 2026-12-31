"""Conservative extraction from documented, explicitly labelled fields only."""

import json
import re
from decimal import Decimal
from ..mapping import normalize
from ..parsers.messages import valid_market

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
    "markets": "market",
}
NUMBER = re.compile(r"(-?)(\$?)([0-9]+(?:\.[0-9]+)?)(?:\s*(USD|¢))?")


def extract(action, message, url=None):
    text = message.raw_text
    timestamp = message.edit_date or message.date
    fields = {}
    for line in text.splitlines():
        label, sep, value = line.strip().partition(":")
        field = LABELS[action].get(label.strip())
        if not field or not sep:
            continue
        match = NUMBER.fullmatch(value.strip())
        if not match or field in fields:
            return None
        sign, dollar, number, unit = match.groups()
        if unit == "¢":
            if dollar or field not in ("yes", "no"):
                return None
            number = format(Decimal(number + "E-2"), "f")
        elif not dollar and unit != "USD" and field not in ("yes", "no"):
            return None
        fields[field] = sign + number
    if not fields:
        return None
    if action == "markets":
        if not valid_market(url):
            return None
        fields["url"] = url
    payload = json.dumps(
        dict(
            kind=KINDS[action],
            original_id=str(message.id),
            updated_at=timestamp.isoformat(),
            currency="USD",
            **fields,
        )
    )
    normalize(payload)
    return payload
