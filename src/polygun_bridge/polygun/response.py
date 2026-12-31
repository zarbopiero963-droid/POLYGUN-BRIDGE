"""Conservative extraction from documented, explicitly labelled fields only."""

import json
import re
from decimal import Decimal
from ..mapping import normalize
from ..security.inline import sensitive, prohibited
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


def market_links(message):
    links = set(re.findall(r"https://[^\s]+", message.raw_text or ""))
    links.update(getattr(entity, "url", None) for entity in message.entities or [])
    links.update(
        getattr(button, "url", None) for row in message.buttons or [] for button in row
    )
    return sorted(
        link
        for link in links
        if valid_market(link) and not sensitive(link) and not prohibited(link)
    )


def extract(action, message, url=None):
    text = message.raw_text
    timestamp = message.edit_date or message.date
    fields = {}
    if action == "markets":
        links = market_links(message)
        if url is None:
            if not links:
                return None
            return json.dumps(
                dict(
                    kind="market_list",
                    original_id=str(message.id),
                    updated_at=timestamp.isoformat(),
                    urls=links,
                )
            )
        if links and links != [url]:
            return None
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
