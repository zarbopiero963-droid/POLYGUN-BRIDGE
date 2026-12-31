"""Non-configurable policy. A label, even a familiar one, grants no authority."""

import re
import unicodedata
from urllib.parse import unquote
from enum import StrEnum
from hashlib import sha256


class Category(StrEnum):
    INFO = "information"
    NAV = "navigation"
    CONFIG = "configuration"
    OWNER = "owner_only"
    DENY = "permanent"
    UNKNOWN = "unknown"


def prohibited(value):
    value = unicodedata.normalize("NFKC", unquote(unquote(value))).casefold()
    compact = "".join(c for c in value if c.isalnum())
    return any(
        token in compact
        for token in (
            "withdraw",
            "cashout",
            "transferout",
            "sendfunds",
            "prelev",
            "preliev",
            "retirar",
            "retiro",
            "retrait",
            "auszahl",
            "вывод",
            "снять",
            "提现",
            "提款",
            "出金",
            "سحب",
            "privatekey",
            "privkey",
            "export",
            "seed",
            "mnemonic",
            "recoveryphrase",
            "revealkey",
            "secretkey",
            "showkey",
            "chiaveprivata",
            "frasedirecupero",
            "claveprivada",
            "cléprivée",
            "privaterschlüssel",
            "приватныйключ",
            "私钥",
            "助记词",
            "秘密鍵",
        )
    )


def sensitive(value):
    # Avoid treating long, ordinary link slugs as credentials.
    value = re.sub(
        r"https://(?:www\.)?polymarket\.com/(?:event|market)/[a-zA-Z0-9_/-]+",
        lambda m: m.group() if re.search(r"[a-fA-F0-9]{48,}", m.group()) else " ",
        value,
    )
    return bool(
        re.search(
            r"(?i)(?:[a-f0-9]{48,}|[A-Za-z0-9_+/=-]{42,}|(?:[^\W\d_]+[\s,;]+){11}[^\W\d_]+)",
            value,
        )
    )


def describe(button, rules):
    label = button.text or ""
    data = getattr(button, "data", None)
    url = getattr(button, "url", None)
    raw = getattr(button, "button", None)
    inner = getattr(raw, "type", raw)
    kind = type(inner).__name__
    if url:
        kind = "url"
    elif isinstance(data, bytes) and data:
        kind = "callback"
    elif getattr(button, "inline_query", None) is not None:
        kind = "input"
    target = (
        data
        if isinstance(data, bytes)
        else (url or getattr(button, "inline_query", None) or "").encode()
    )
    decoded = target.decode("utf8", "ignore")
    category = rules.get(label, Category.UNKNOWN)
    if kind == "InlineButtonTypeBuy":
        category = Category.OWNER
    if kind in (
        "InlineButtonTypeCopy",
        "InlineButtonTypeUrlAuth",
        "InlineButtonTypeWebView",
    ):
        category = Category.DENY
    if (
        prohibited(label)
        or prohibited(decoded)
        or sensitive(label)
        or sensitive(decoded)
        or getattr(inner, "requires_password", False)
    ):
        category = Category.DENY
    # Retain exact trusted UI vocabulary and short printable unknown labels only.
    if (
        sensitive(label)
        or not label.isprintable()
        or prohibited(label)
        or len(label) > 40
        or len(label.split()) > 5
    ):
        label = None
        category = Category.DENY
    fingerprint = (
        sha256(target).hexdigest() if target and category != Category.DENY else None
    )
    return label, kind, fingerprint, category


# Only code-reviewed bindings belong here. Never populate them from observations,
# Telegram commands, environment variables, or operator preferences.
_REVIEWED = frozenset()


def authorized(provider, peer, version, menu, action, button, rules):
    label, kind, digest, category = describe(button, rules)
    return bool(
        kind == "callback"
        and digest
        and category in (Category.INFO, Category.NAV)
        and not prohibited(action)
        and not prohibited(menu)
        and (provider, peer, version, menu, action, label, digest) in _REVIEWED
    )


async def press(provider, peer, version, menu, action, button, rules):
    if not authorized(provider, peer, version, menu, action, button, rules):
        raise PermissionError("unapproved inline action")
    return await button.click()
