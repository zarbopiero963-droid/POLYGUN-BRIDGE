"""Recognizing an observed label never grants permission to press it."""

import asyncio
import time
from types import MappingProxyType

from telethon import events

from ..security.inline import Category, describe, plain, press
from .catalog import INFO_ACTIONS, RULES, MenuMismatch
from .response import extract

OBSERVED = (
    "Markets",
    "Copy Trade",
    "Portfolio",
    "Wallet",
    "TP/SL",
    "AutoPilot",
    "Parlays",
    "Perps",
    "Smart Wallets",
    "Refresh",
    "Limit Orders",
    "Referrals",
    "Settings",
    "Help",
    "English",
    "Casino",
)
READS = frozenset(("markets", "portfolio", "balance", "orders"))
# Only reviewed (bot id, operation, exact callback bytes) -> screen validator.
# Screenshots provide no such binding. No configuration or bot override.
VERIFIED = MappingProxyType({})


class UnverifiedButton(MenuMismatch):
    pass


label = plain


def select_button(peer, action, buttons):
    if action not in READS:
        raise MenuMismatch
    names = {INFO_ACTIONS[action]}
    if action == "markets":
        names.add("Markets")
    matches = [b for b in buttons if label(b.text) in names]
    if len(matches) != 1:
        raise MenuMismatch
    button = matches[0]
    data = button.data
    raw = button.button
    kind = getattr(raw, "type", raw)
    if (
        describe(button, RULES)[3] not in (Category.INFO, Category.NAV)
        or type(data) is not bytes
        or not 1 <= len(data) <= 64
        or getattr(kind, "requires_password", False)
        or getattr(button, "url", None)
        or sum(b.data == data for b in buttons) != 1
    ):
        raise MenuMismatch
    validate = VERIFIED.get((peer, action, data))
    if validate is None:
        raise UnverifiedButton
    return button, validate


def incoming(message, peer):
    if (
        message.chat_id != peer
        or message.sender_id != peer
        or message.out
        or getattr(message, "fwd_from", None) is not None
        or getattr(message, "via_bot_id", None) is not None
        or type(message.id) is not int
        or message.id <= 0
    ):
        raise MenuMismatch


def direct_reply(message, peer, anchor):
    incoming(message, peer)
    reference = getattr(message, "reply_to_msg_id", None)
    if (
        type(anchor) is not int
        or anchor <= 0
        or message.id <= anchor
        or type(reference) is not int
        or reference != anchor
        or getattr(getattr(message, "reply_to", None), "reply_to_peer_id", None)
        is not None
        or not (message.raw_text or "").strip()
    ):
        raise MenuMismatch


async def navigate(client, conv, peer, action, check, catalog=None):
    messages = await client.get_messages(peer, limit=1)
    if not messages:
        raise MenuMismatch
    last = messages[0]
    incoming(last, peer.id)
    check()
    screen = catalog.observe(last) if catalog else None
    button, validate = select_button(
        peer.id, action, [b for row in last.buttons or [] for b in row]
    )
    # Conversation.get_edit(last.id) only returns edits of *higher* IDs.
    # Register before clicking, including updates arriving during the RPC.
    edited = asyncio.get_running_loop().create_future()
    ambiguous = False

    async def on_edit(event):
        nonlocal ambiguous
        if event.chat_id == peer.id and event.id == last.id:
            if edited.done():
                ambiguous = True
            else:
                edited.set_result(event.message)

    builder = events.MessageEdited(chats=peer.id, incoming=True)
    client.add_event_handler(on_edit, builder)
    response = None
    try:
        check()
        started = int(time.time())
        version = catalog.manifest.mapping if catalog else "4"
        menu = catalog.menu(screen) if catalog else "unclassified"
        if catalog and menu != "dashboard":
            raise MenuMismatch
        await press("polygun", peer.id, version, menu, action, button, RULES)
        response = asyncio.ensure_future(conv.get_response(last.id))
        await asyncio.wait((edited, response), return_when=asyncio.FIRST_COMPLETED)
        if ambiguous or (edited.done() and response.done()):
            raise MenuMismatch
        if edited.done():
            reply = edited.result()
            incoming(reply, peer.id)
            if (
                reply.id != last.id
                or getattr(reply, "reply_to_msg_id", None)
                != getattr(last, "reply_to_msg_id", None)
                or not reply.edit_date
                or reply.edit_date.timestamp() < started
                or (last.edit_date and reply.edit_date <= last.edit_date)
                or not (reply.raw_text or "").strip()
                or reply.raw_text == last.raw_text
            ):
                raise MenuMismatch
        else:
            reply = response.result()
            direct_reply(reply, peer.id, last.id)
        if validate(reply) is not True:
            raise MenuMismatch
        check()
        if catalog:
            target = catalog.observe(
                reply, parent=last.id if last.id != reply.id else None
            )
            if not extract(action, reply) or not catalog.associate(
                screen, button, target
            ):
                raise MenuMismatch
        return reply
    finally:
        client.remove_event_handler(on_edit, builder)
        edited.cancel()
        if response is not None:
            response.cancel()
            await asyncio.gather(response, return_exceptions=True)
