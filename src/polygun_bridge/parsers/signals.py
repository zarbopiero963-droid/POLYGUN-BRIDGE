"""Whole-message grammar. Never fallback to URL extraction on malformed signals."""

import json
import re
from datetime import UTC, datetime, timedelta

from ..models import Selection
from ..signals.contract import (
    FIELDS,
    IT_FIELDS,
    ITALIAN,
    LABELS,
    MARKETS,
    PERIODS,
    TOTALS,
    Signal,
    number,
)
from .messages import LINK, Parsed, unique, valid_market


def fields(body, fmt, p):
    if fmt == "columns":
        values = [x.strip() for x in body.split(p.separator)]
        if not p.columns or not all(values) or len(values) != len(p.columns):
            raise ValueError
        return dict(zip(p.columns, values, strict=True))
    names = {**p.fields}
    if p.language != "en":
        names.update(IT_FIELDS)
    if fmt.startswith("json:"):
        key = fmt[5:].casefold().replace("_", " ")
        if key in FIELDS or key in names:
            raise ValueError
        names[key] = "url"
    if fmt.startswith("json") or (fmt == "auto" and body.startswith("{")):
        data = json.loads(
            body, object_pairs_hook=unique, parse_float=str, parse_int=str
        )
        if not isinstance(data, dict) or (
            fmt.startswith("json:") and fmt[5:] not in data
        ):
            raise ValueError
        pairs = data.items()
    elif fmt in ("compact", "natural") or (
        fmt in ("auto", "text")
        and body.startswith("https://")
        and not re.fullmatch(LINK, body)
    ):
        url, tail = body.split(maxsplit=1)
        if tail.startswith("+ "):
            tail = tail[2:].strip()
        choice, side = tail.rsplit(maxsplit=1)
        for prefix, language in [("scelgo ", "it"), ("i choose ", "en")]:
            if (
                p.language in ("auto", language)
                and choice.casefold().startswith(prefix)
                and fmt != "compact"
            ):
                choice = choice[len(prefix) :]
        return {"url": url, "selection": choice, "outcome": side}
    elif fmt in ("standard", "auto", "text"):
        pairs = []
        for line in body.splitlines():
            if line.startswith("https://") and fmt != "standard":
                pairs.append(("url", line))
            else:
                key, sep, value = line.partition(":")
                if not sep:
                    raise ValueError
                pairs.append((key, value))
    else:
        raise ValueError
    result = {}
    for key, v in pairs:
        k = key.strip().casefold().replace("_", " ")
        k = names.get(k, k)
        if k not in FIELDS or k in result or type(v) != str or not v.strip():
            raise ValueError
        result[k] = v.strip()
    return result


def normalize(data, p, received, now):
    if not valid_market(data["url"]):
        raise ValueError
    expires = received + timedelta(seconds=p.ttl)
    if "timestamp" in data:
        stamp = datetime.fromisoformat(data["timestamp"])
        if stamp.tzinfo is None or stamp > now:
            raise ValueError
        expires = min(expires, stamp + timedelta(seconds=p.ttl))
    if received > now or expires <= now:
        return Parsed("uncertain", {}, "stale")
    aliases = dict(p.aliases)
    if p.language != "en":
        aliases.update(ITALIAN)
    market = data.get("market", "").casefold() or None
    if market and market not in MARKETS:
        raise ValueError
    choice = data["selection"].casefold()
    line = data.get("line")
    match = re.fullmatch(r"(.+?) ([+-]?[0-9.]+)", choice)
    if match:
        choice, token = match.groups()
        if line is not None:
            raise ValueError
        line = token
    label = aliases.get(choice, choice)
    if market == "exact score":
        if not re.fullmatch("[0-9]{1,3}-[0-9]{1,3}", label):
            raise ValueError
    elif label not in (MARKETS[market] if market else LABELS):
        raise ValueError
    participant = data.get("participant")
    if (
        label in {"win", "proposition", "handicap", "spread"}
        or (market or "").startswith("player ")
    ) and not participant:
        raise ValueError
    if not market and label not in {"over", "under", "home", "away", "draw", "btts"}:
        raise ValueError
    needs_line = label in ("over", "under") or market in ("spread", "handicap")
    if needs_line != (line is not None):
        raise ValueError
    if line is not None:
        if line.startswith("+"):
            line = line[1:]
            if line.startswith("-"):
                raise ValueError
        line = number(line)
        if (market in TOTALS or label in ("over", "under")) and line < 0:
            raise ValueError
    period = data.get("period", "").casefold() or None
    if p.language != "en":
        period = PERIODS.get(period, period)
    if period and not re.fullmatch(
        r"full|first half|second half|(?:period|quarter|set|inning|half) [1-9][0-9]?",
        period,
    ):
        raise ValueError
    side = data["outcome"].upper()
    if side not in ("YES", "NO"):
        raise ValueError
    meta = {
        k: data[k]
        for k in ("sport", "event", "competition", "participant")
        if k in data
    }
    if any(not re.fullmatch(r"[\w][\w .'-]{0,79}", v) for v in meta.values()):
        raise ValueError
    meta.pop("participant", None)
    order = data.get("order", p.order or "").casefold() or None
    amount = (
        number(data["amount"].removesuffix(" USD")) if "amount" in data else p.amount
    )
    if p.precedence == "reject" and (
        (p.amount is not None and amount != p.amount) or (p.order and order != p.order)
    ):
        return Parsed("rejected", {}, "parameter_conflict")
    if amount is not None and amount <= 0:
        raise ValueError
    cap = number(data["max price"]) if "max price" in data else p.max_price
    if cap is not None and (
        not 0 < cap <= 1 or p.max_price is not None and cap > p.max_price
    ):
        return Parsed("rejected", {}, "price_conflict")
    if order == "limit" and cap is None:
        raise ValueError
    price = number(data["price"]) if "price" in data else None
    if price is not None and not 0 < price <= (cap or 1):
        raise ValueError
    odds = number(data["decimal odds"]) if "decimal odds" in data else None
    american = None
    if "american odds" in data:
        token = data["american odds"]
        if not re.fullmatch(r"[+-][1-9][0-9]{2,8}", token):
            raise ValueError
        american = number(token.removeprefix("+"))
    if (
        sum(v is not None for v in (odds, american, price)) > 1
        or odds is not None
        and odds <= 1
    ):
        raise ValueError
    signal = Signal(
        url=data["url"],
        market=market,
        line=line,
        period=period,
        selection=Selection(label=label, participant=participant, outcome=side),
        expires=expires,
        order=order,
        amount=amount,
        max_price=cap,
        price=price,
        decimal_odds=odds,
        american_odds=american,
        **meta,
    )
    return Parsed(
        "uncertain",
        signal.model_dump(mode="json", exclude_none=True),
        "unverified_market",
    )


def parse(body, fmt, p, received, now=None):
    now = now or datetime.now(UTC)
    try:
        if len(body) > 4096 or not received.tzinfo:
            raise ValueError
        body = body.strip()
        if p.prefix:
            if not body.startswith(p.prefix + " "):
                return Parsed("rejected", {}, "filtered")
            body = body[len(p.prefix) :].strip()
        data = fields(body, fmt, p)
        if p.sport and data.get("sport", "").casefold() != p.sport.casefold():
            return Parsed("rejected", {}, "filtered")
        # Legacy informational links remain independent of signals.
        if (
            (fmt in ("auto", "text", "json") or fmt.startswith("json:"))
            and set(data) <= {"url", "amount"}
            and valid_market(data["url"])
        ):
            if "amount" in data and number(data["amount"]) <= 0:
                raise ValueError
            if not 0 <= (now - received).total_seconds() < p.ttl:
                return Parsed("uncertain", {}, "stale")
            data["expires"] = (received + timedelta(seconds=p.ttl)).isoformat()
            return Parsed("accepted", data, "market_link")
        if not {"selection", "outcome", "url"} <= data.keys():
            return Parsed("rejected", {}, "incomplete_signal")
        return normalize(data, p, received, now)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return Parsed("rejected", {}, "invalid_signal")
