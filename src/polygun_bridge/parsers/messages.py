import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

LINK = r"https://(?:www\.)?polymarket\.com/(?:(?:it|en|es|fr|de|pt|pl|ja|ko|zh)/)?(?:sports|event|market)/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+){0,5}/?"


def valid_market(url):
    return isinstance(url, str) and len(url) <= 1024 and bool(re.fullmatch(LINK, url))


def _legacy_link(url):
    return isinstance(url, str) and bool(
        re.fullmatch(
            r"https://(?:www\.)?polymarket\.com/(?:event|market)/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)?/?",
            url,
        )
    )


@dataclass
class Parsed:
    status: str
    fields: dict
    reason: str


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError
    return result


def parse_message(body, *, now=None, fmt="auto", minimum=None):
    now = now or datetime.now(UTC)
    fields = {}
    try:
        if fmt.startswith("json:"):
            alias = fmt[5:]
            if not re.fullmatch(r"[a-zA-Z_]{1,40}", alias):
                raise ValueError
            incoming = json.loads(body, object_pairs_hook=unique, parse_float=str)
            if (
                not isinstance(incoming, dict)
                or alias not in incoming
                or "url" in incoming
            ):
                raise ValueError
            incoming["url"] = incoming.pop(alias)
            body = json.dumps(incoming)
            fmt = "json"
        if fmt not in ("auto", "text", "json"):
            raise ValueError
        if fmt == "json" or body.lstrip().startswith(("{", "[")):
            data = json.loads(body, object_pairs_hook=unique, parse_float=str)
            if not isinstance(data, dict) or not all(
                type(v) in (str, int) and str(v).strip() for v in data.values()
            ):
                raise ValueError
            fields = data
        else:
            fields = unique(re.findall(r"(?m)^([a-z_]+):[ \t]*(.*)$", body))
            links = re.findall(r"(?i)https?://\S+", body)
            if len(links) != 1:
                return Parsed("uncertain", fields, "ambiguous_or_missing_url")
            if fields.get("url", links[0]) != links[0]:
                raise ValueError
            fields["url"] = links[0]
        if not _legacy_link(fields.get("url")):
            raise ValueError
        for key in ("amount", "price", "odds"):
            if key in fields:
                n = Decimal(fields[key])
                if (
                    not n.is_finite()
                    or n <= 0
                    or (key == "amount" and minimum is not None and n < minimum)
                    or (key == "price" and n > 1)
                ):
                    raise ValueError
        if "timestamp" in fields:
            age = (now - datetime.fromisoformat(fields["timestamp"])).total_seconds()
            if not 0 <= age <= 3600:
                return Parsed("uncertain", fields, "stale")
        if any(
            not str(v).strip() or (k != "url" and "://" in str(v))
            for k, v in fields.items()
        ):
            return Parsed("uncertain", fields, "ambiguous")
        return Parsed("accepted", fields, "market_link")
    except (ValueError, TypeError, InvalidOperation, OverflowError, RecursionError):
        return Parsed("rejected", {}, "invalid_message")
