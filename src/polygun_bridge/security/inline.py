"""Non-configurable policy. A label, even a familiar one, grants no authority."""

import re
import unicodedata
from enum import StrEnum
from hashlib import sha256
from urllib.parse import unquote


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
            "transfer",
            "trasfer",
            "sendmoney",
            "envoyerfonds",
            "enviarfondos",
            "перевод",
            "转账",
            "inviafondi",
            "sacar",
            "retirer",
            "auszahlung",
            "esportachiav",
            "esportaseed",
            "mostrachiave",
            "fraseseme",
            "seedphrase",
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


def plain(text):
    return re.sub(
        r"^[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f ]+|[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f ]+\Z",
        "",
        text,
    )


def _restricted(value):
    value = unicodedata.normalize("NFKC", unquote(unquote(value)))
    value = "".join(c for c in value if unicodedata.category(c) != "Cf")
    return (
        prohibited(value)
        or sensitive(value)
        or bool(
            re.search(
                r"(?i)(?:otp|key[=:]|pin\b|password|passcode|passwd|token|secret|api[ _-]?(?:hash|key)|"
                r"auth(?:orization)?\b|session|bearer|login|codice|verification|"
                r"\bcode\b|[a-f0-9]{32,}|\d(?:[ ._-]*\d){3,}|://[^/\s]+@)",
                value,
            )
        )
    )


def describe(button, rules, *, fingerprint=None):
    label = button.text or ""
    data = getattr(button, "data", None)
    url = getattr(button, "url", None)
    raw = getattr(button, "button", None)
    inner = getattr(raw, "type", raw)
    native = type(inner).__name__
    kind = (
        native if native.startswith(("KeyboardButton", "InlineButtonType")) else "other"
    )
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
    category = rules.get(plain(label), Category.UNKNOWN)
    if native in ("InlineButtonTypeBuy", "KeyboardButtonBuy"):
        category = Category.OWNER
    if native in (
        "KeyboardButtonCopy",
        "KeyboardButtonUrlAuth",
        "KeyboardButtonWebView",
        "KeyboardButtonSimpleWebView",
        "KeyboardButtonRequestPhone",
        "KeyboardButtonRequestGeoLocation",
        "InlineButtonTypeCopy",
        "InlineButtonTypeUrlAuth",
        "InlineButtonTypeWebView",
    ):
        category = Category.DENY
    if (
        _restricted(label)
        or _restricted(decoded)
        or getattr(inner, "requires_password", False)
    ):
        category = Category.DENY
    # Never retain arbitrary text, even a short unknown label may be an OTP.
    if not label.isprintable() or len(label) > 40 or len(label.split()) > 5:
        label = None
        category = Category.DENY
    if category == Category.DENY or plain(label) not in rules:
        label = None
    token = None
    if fingerprint and target and category != Category.DENY:
        token = fingerprint(target)
    return label, kind, token, category


# Only code-reviewed bindings belong here. Never populate them from observations,
# Telegram commands, environment variables, or operator preferences.
_REVIEWED = frozenset()


def authorized(provider, peer, version, menu, action, button, rules):
    label, kind, digest, category = describe(
        button, rules, fingerprint=lambda data: sha256(data).hexdigest()
    )
    return bool(
        kind == "callback"
        and digest
        and category in (Category.INFO, Category.NAV)
        and label is not None
        and not prohibited(action)
        and not prohibited(menu)
        and (provider, peer, version, menu, action, label, digest) in _REVIEWED
    )


async def press(provider, peer, version, menu, action, button, rules):
    if not authorized(provider, peer, version, menu, action, button, rules):
        raise PermissionError("unapproved inline action")
    return await button.click()


def input_prompt(message):
    markup = getattr(message, "reply_markup", None)
    return bool(
        getattr(markup, "placeholder", None)
        or getattr(markup, "force_reply", False)
        or type(markup).__name__ == "ReplyKeyboardForceReply"
    )
