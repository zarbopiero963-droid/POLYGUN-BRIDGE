"""Pin a Telegram bot and verify a strictly declarative, passive read profile."""

import asyncio
import json
import re
import time
from datetime import UTC, datetime

from telethon import errors, utils
from telethon.tl import types

from ..core.consultation import guard
from ..mapping import normalize
from ..models import Freshness
from ..parsers.messages import valid_market
from ..queue.intake import restricted
from ..security.inline import Category, input_prompt
from ..sources.profiles import safe_name
from ..telegram.freshness import classify
from .base import Capability, Evidence, Manifest, Result, State
from .navigation import ROUTES, reviewed_read
from .recovery import deadline
from .screens import Catalog

SHAPES = {
    "balance": ("balance", "balance"),
    "portfolio": ("portfolio_summary", "positions_value"),
    "orders": ("orders_summary", "locked"),
    "markets": ("market_list", "urls"),
}


def wait_key(peer):
    return f"telegram/flood/{peer}"


async def checked(db, peer, operation, timeout=20):
    key = wait_key(peer)
    if deadline(db.get_setting(key, "0")) > time.time():
        raise PermissionError
    try:
        async with asyncio.timeout(timeout):
            return await operation()
    except errors.FloodError as exc:
        db.set_setting(
            key,
            str(
                max(
                    time.time() + getattr(exc, "seconds", 60),
                    float(db.get_setting(key, "0")),
                )
            ),
        )
        raise


async def source_identity(reg, chat, bot_id):
    ident = int(chat)
    if not 0 < abs(ident) < 2**63 or ident in reg.peer_ids | {bot_id, 777000}:
        raise PermissionError
    entity = await checked(reg.db, ident, lambda: reg.client.get_entity(ident))
    if (
        utils.get_peer_id(entity) != ident
        or getattr(entity, "deleted", False)
        or getattr(entity, "left", False)
        or getattr(entity, "deactivated", False)
    ):
        raise PermissionError
    if isinstance(entity, types.User):
        if ident == reg.service.owner_id:
            return "saved_messages"
        return "bot" if entity.bot else "private_chat"
    if isinstance(entity, (types.Channel, types.Chat)):
        prefix = "public" if getattr(entity, "username", None) else "private"
        return prefix + (
            "_channel" if getattr(entity, "broadcast", False) else "_group"
        )
    raise PermissionError


def profile_key(owner, name):
    return f"passive/{owner}/{name}"


def validate(key, username, peer, labels):
    if (
        not re.fullmatch("[a-z][a-z0-9_]{0,30}", key)
        or type(peer) != int
        or not 0 < peer < 2**63
        or not re.fullmatch("[a-zA-Z0-9_]{4,32}", username)
        or any(
            word in (key + username).casefold().replace("_", "")
            for word in ("polycopy", "polygun")
        )
        or restricted(key)
        or restricted(username)
        or not labels
        or not labels.keys() <= SHAPES.keys()
        or len(set(labels.values())) != len(labels)
    ):
        raise ValueError
    seen = set()
    for action, spec in labels.items():
        for field, label in schema(action, spec):
            if label.casefold() in seen:
                raise ValueError
            seen.add(label.casefold())


def schema(action, spec):
    extra = {
        "markets": {"urls"},
        "balance": {"fees", "pnl"},
        "portfolio": {"total_pnl", "total_volume"},
        "orders": set(),
    }
    if not isinstance(spec, str) or len(spec) > 400:
        raise ValueError
    lines = spec.split("\n")
    if len(lines) > 8:
        raise ValueError
    result = [(SHAPES[action][1], lines[0])]
    for line in lines[1:]:
        field, sep, label = line.partition("=")
        if (
            not sep
            or field not in extra[action]
            or (field != "urls" and field in dict(result))
        ):
            raise ValueError
        result.append((field, label))
    for _, label in result:
        safe_name(label)
        if restricted(label) or not re.fullmatch(
            r"[^\W\d_]+(?: [^\W\d_]+){0,3}", label
        ):
            raise ValueError
    return result


class Passive:
    verified_signal_markets = frozenset()

    def __init__(self, reg, key, username, peer, labels, version):
        validate(key, username, peer, labels)
        self.client, self.db = reg.client, reg.db
        self.username = username
        self.labels = dict(labels)
        self.peer = None
        routes = {
            menu: (label,)
            for (name, ident, mapping, action), (menu, label) in ROUTES.items()
            if (name, ident, mapping) == (key, peer, f"passive-{version}")
            and action in labels
        }
        self.manifest = Manifest(
            menus=routes,
            id=key,
            name=username,
            adapter="passive-1",
            mapping=f"passive-{version}",
            telegram_id=peer,
            docs="https://core.telegram.org/api",
            capabilities={
                action: Capability(state=State.PARTIAL, evidence=(Evidence.OBSERVED,))
                for action in labels
            },
            formats=tuple(f"{k}={v}" for k, v in sorted(labels.items())),
            limits=("Solo dati visibili verificati, senza verifica economica",),
        )
        self.catalog = Catalog(
            self.db,
            reg.scope(key),
            self.manifest,
            {names[0]: Category.INFO for names in routes.values()},
        )

    def retry_at(self):
        return float(self.db.get_setting(wait_key(self.manifest.telegram_id), "0"))

    async def connect(self):
        self.peer = await identity(
            self.client, self.username, self.manifest.telegram_id
        )

    async def close(self):
        self.peer = None

    def payload(self, message, action, argument):
        peer = self.manifest.telegram_id
        text = message.raw_text or ""
        if (
            message.chat_id != peer
            or message.sender_id != peer
            or message.out
            or type(message.id) != int
            or message.id <= 0
            or getattr(message, "fwd_from", None)
            or getattr(message, "via_bot_id", None)
            or input_prompt(message)
            or restricted(text)
            or len(text) > 4096
        ):
            raise ValueError
        data = {
            "kind": SHAPES[action][0],
            "original_id": str(message.id),
            "updated_at": (message.edit_date or message.date).isoformat(),
        }
        for (field, label), line in zip(
            schema(action, self.labels[action]), text.split("\n"), strict=True
        ):
            prefix = label + ": "
            if not line.startswith(prefix):
                raise ValueError
            value = line[len(prefix) :]
            if field == "urls":
                urls = data.setdefault(field, [])
                if not valid_market(value) or value in urls:
                    raise ValueError
                urls.append(value)
            else:
                sign = "-?" if field in {"pnl", "total_pnl"} else ""
                if not re.fullmatch(sign + r"[0-9]{1,12}(?:\.[0-9]{1,12})? USD", value):
                    raise ValueError
                data[field] = value[:-4]
                data["currency"] = "USD"
        if argument is not None and data.get("urls") != [argument]:
            raise ValueError
        raw = json.dumps(data)
        normalize(raw)
        return raw

    async def read(self, action, argument):
        if action not in self.labels or not self.peer:
            raise PermissionError
        guard.get()()
        messages = await self.client.get_messages(self.peer, limit=1)
        guard.get()()
        if len(messages) != 1:
            return Result(state="missing")
        message = (
            await reviewed_read(self, action, messages[0])
            if argument is None
            else messages[0]
        )
        age = classify(message)
        if age != Freshness.RECENT:
            return Result(state="unknown", freshness=age)
        self.catalog.observe(message)
        try:
            raw = self.payload(message, action, argument)
        except ValueError:
            return Result(state="unknown")
        return Result(state="received", freshness=age, payload=raw)


async def install(
    reg,
    bot_id,
    key,
    username,
    peer,
    action,
    label,
    *,
    restore_labels=None,
    preview=False,
):
    """Observe evidence before saving. New and revised profiles start paused."""
    old = reg.slots.get(key)
    if (
        reg.stopped
        or peer in {bot_id, 777000, reg.service.owner_id}
        or reg.db.execute(
            "SELECT 1 FROM sources WHERE telegram_id=?", (str(peer),)
        ).fetchone()
    ):
        raise PermissionError
    if old:
        if (
            not isinstance(old.adapter, Passive)
            or old.adapter.manifest.telegram_id != peer
            or old.adapter.username != username
            or not reg.paused(key)
            or old.resources
            or old.task
            or old.closing
            or old.connecting
            or reg._waiting(old)
        ):
            raise PermissionError
    elif peer in reg.peer_ids:
        raise PermissionError
    path = profile_key(reg.service.owner_id, key)
    previous = json.loads(reg.db.get_setting(path, "{}"))
    if previous and (
        not old or previous["peer"] != peer or previous["username"] != username
    ):
        raise PermissionError
    labels = previous.get("labels", {}) | {action: label}
    if restore_labels is not None:
        if not old or action not in restore_labels:
            raise PermissionError
        labels = restore_labels
    version = previous.get("version", 0) + 1
    profile = {
        "key": key,
        "username": username,
        "peer": peer,
        "labels": labels,
        "version": version,
    }
    candidate = Passive(reg, **profile)

    async def verify():
        await candidate.connect()
        messages = await reg.client.get_messages(candidate.peer, limit=1)
        if len(messages) != 1 or classify(messages[0]) != Freshness.RECENT:
            raise ValueError
        candidate.payload(messages[0], action, None)
        return messages[0].id

    try:
        observed = await checked(reg.db, peer, verify, old.timeout if old else 20)
    finally:
        await candidate.close()
    if (
        reg.stopped
        or old is not reg.slots.get(key)
        or (old and (not reg.paused(key) or old.resources or old.closing))
    ):
        raise PermissionError
    if preview:
        return version
    if old:
        reg.slots.pop(key)
        reg.peer_ids.remove(peer)
    try:
        reg.register(candidate)
    except Exception:
        if old:
            reg.slots[key] = old
            reg.peer_ids.add(peer)
        raise
    await reg.set_enabled(reg.service.owner_id, key, False)
    reg.db.set_setting(
        f"proof/{reg.service.owner_id}/{key}/{version}",
        json.dumps(
            {
                "source_message": observed,
                "action": action,
                "observed": datetime.now(UTC).isoformat(),
                "profile": profile,
            }
        ),
    )

    reg.db.set_setting(path, json.dumps(profile))


def load_profiles(reg):
    owner = reg.service.owner_id
    for row in reg.db.execute(
        "SELECT key,value FROM settings WHERE key GLOB ?", (f"passive/{owner}/*",)
    ).fetchall():
        try:
            profile = json.loads(row[1])
            key = profile["key"]
            proof = json.loads(
                reg.db.get_setting(f"proof/{owner}/{key}/{profile['version']}", "{}")
            )
            if (
                row[0] != profile_key(owner, key)
                or proof.get("profile") != profile
                or not proof.get("source_message")
            ):
                raise ValueError
            reg.register(Passive(reg, **profile))
        except (ValueError, TypeError, KeyError, OSError, AttributeError):
            reg.unavailable.add(row[0].split("/")[-1])


async def identity(client, username, ident):
    peer = await client.get_entity("@" + username)
    if (
        not peer.bot
        or type(peer.id) != int
        or peer.id != ident
        or not peer.username
        or peer.username.casefold() != username.casefold()
        or getattr(peer, "deleted", False)
    ):
        raise PermissionError
    return peer
