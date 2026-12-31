"""Owner-initiated read-only navigation. Never click by fuzzy text."""

import asyncio
from telethon import events
from .response import market_links, extract
from .wait import check_wait, defer

from telethon.errors import FloodWaitError

from polygun_bridge.parsers.messages import valid_market

from .catalog import INFO_ACTIONS, MenuMismatch, DOCUMENTED_BUTTONS
from ..mapping import menu_status


class Reader:
    def __init__(self, client, peer, service):
        self.client, self.peer, self.service = client, peer, service
        self.lock = asyncio.Lock()

    def check(self):
        check_wait(self.service.db, self.peer.id)
        state = self.service.status()
        if not state["running"] or state["paused"] or state["emergency_stop"]:
            raise MenuMismatch

    async def consult(self, actor, command):
        from polygun_bridge.security.access import assert_owner

        assert_owner(actor, self.service.owner_id)
        if self.lock.locked():
            raise MenuMismatch
        async with self.lock:
            self.check()
            try:
                async with asyncio.timeout(25):
                    return await self.read(command)
            except FloodWaitError as exc:
                defer(self.service.db, self.peer.id, exc)
                raise MenuMismatch from None

    async def read(self, command):
        cmd, *args = command.split()
        url = None
        if cmd == "/markets" and args:
            (url,) = args
            if not valid_market(url):
                raise MenuMismatch
        elif args or cmd not in ("/markets", "/balance", "/portfolio", "/orders"):
            raise MenuMismatch
        async with self.client.conversation(self.peer, timeout=18) as conv:
            if url:
                self.check()
                sent = await conv.send_message(url, link_preview=False)
                reply = await conv.get_response(sent)
                if reply.id <= sent.id or (
                    reply.reply_to_msg_id != sent.id
                    and (
                        reply.reply_to_msg_id is not None
                        or market_links(reply) != [url]
                    )
                ):
                    raise MenuMismatch
            else:
                messages = await self.client.get_messages(self.peer, limit=1)
                if not messages:
                    raise MenuMismatch
                last = messages[0]
                if last.out or last.sender_id != self.peer.id:
                    raise MenuMismatch
                buttons = [
                    b
                    for row in last.buttons or []
                    for b in row
                    if isinstance(b.data, bytes) and b.data
                ]
                labels = [b.text for b in buttons]
                if (
                    menu_status([v for v in DOCUMENTED_BUTTONS if v in labels], labels)
                    != "matched"
                ):
                    raise MenuMismatch
                if any(
                    labels.count(INFO_ACTIONS[k]) != 1
                    for k in ("markets", "portfolio", "orders", "balance")
                ):
                    raise MenuMismatch
                self.check()
                button = buttons[labels.index(INFO_ACTIONS[cmd[1:]])]
                # Prefer already visible dashboard aggregates over additional interactions.
                if (
                    cmd in ("/balance", "/orders")
                    and getattr(last, "raw_text", None)
                    and extract(cmd[1:], last)
                ):
                    reply = last
                else:
                    reply = await self.callback_reply(conv, last, button)
            if reply.sender_id != self.peer.id or not reply.raw_text or reply.out:
                raise MenuMismatch
            if reply.chat_id != self.peer.id or reply.fwd_from or reply.via_bot_id:
                raise MenuMismatch
            return reply

    async def callback_reply(self, conv, anchor, button):
        # Register before the click to catch edits arriving before the callback answer.
        edited = asyncio.get_running_loop().create_future()

        async def changed(event):
            msg = event.message
            if (
                msg.id == anchor.id
                and msg.raw_text != anchor.raw_text
                and not edited.done()
            ):
                edited.set_result(msg)

        self.client.add_event_handler(
            changed, events.MessageEdited(chats=self.peer, incoming=True)
        )
        response = None
        try:
            self.check()
            await button.click()
            response = asyncio.ensure_future(conv.get_response(anchor.id))
            done, _ = await asyncio.wait(
                (edited, response), return_when=asyncio.FIRST_COMPLETED
            )
            if len(done) != 1:
                raise MenuMismatch
            if edited in done:
                return edited.result()
            reply = response.result()
            if reply.id <= anchor.id or reply.reply_to_msg_id != anchor.id:
                raise MenuMismatch
            return reply
        finally:
            self.client.remove_event_handler(changed)
            edited.cancel()
            if response is not None:
                response.cancel()
                await asyncio.gather(response, return_exceptions=True)
