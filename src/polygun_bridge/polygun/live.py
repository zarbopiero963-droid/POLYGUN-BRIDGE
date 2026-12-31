"""Owner-initiated read-only navigation. Never click by fuzzy text."""

import asyncio
from telethon import events
from .response import market_links, extract
from .wait import check_wait, defer

from telethon.errors import FloodWaitError

from polygun_bridge.parsers.messages import valid_market

from .catalog import INFO_ACTIONS, MenuMismatch, DOCUMENTED_BUTTONS
from .catalog import RULES
from ..security.inline import press, prohibited, sensitive


class Reader:
    def __init__(self, client, peer, service, catalog=None):
        self.catalog = catalog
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
        button = None
        url = None
        if cmd == "/markets" and args:
            (url,) = args
            if not valid_market(url):
                raise MenuMismatch
        elif args or cmd not in ("/markets", "/balance", "/portfolio", "/orders"):
            raise MenuMismatch
        async with self.client.conversation(self.peer, timeout=18) as conv:
            if url:
                if prohibited(url) or sensitive(url):
                    raise MenuMismatch
                self.check()
                from ..providers.screens import input_prompt

                recent = await self.client.get_messages(self.peer, limit=1)
                if recent:
                    context = recent[0]
                    if (
                        context.out
                        or context.sender_id != self.peer.id
                        or context.chat_id != self.peer.id
                        or context.fwd_from
                        or context.via_bot_id
                        or input_prompt(context)
                        or prohibited(context.raw_text or "")
                        or sensitive(context.raw_text or "")
                    ):
                        raise MenuMismatch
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
                if last.chat_id != self.peer.id or last.fwd_from or last.via_bot_id:
                    raise MenuMismatch
                screen = self.catalog.observe(last) if self.catalog else None
                if prohibited(getattr(last, "raw_text", "") or ""):
                    raise MenuMismatch
                buttons = [
                    b
                    for row in last.buttons or []
                    for b in row
                    if isinstance(b.data, bytes) and b.data
                ]
                labels = [b.text for b in buttons]
                self.check()
                if getattr(last, "raw_text", None) and extract(cmd[1:], last):
                    reply = last
                else:
                    if any(
                        labels.count(INFO_ACTIONS[k]) != 1
                        for k in ("markets", "portfolio", "orders", "balance")
                    ):
                        raise MenuMismatch
                    if (
                        self.catalog
                        and not self.service.db.execute(
                            "SELECT 1 FROM screens WHERE id=? AND menu='dashboard' AND shape='keyboard'",
                            (screen,),
                        ).fetchone()
                    ):
                        raise MenuMismatch
                    button = buttons[labels.index(INFO_ACTIONS[cmd[1:]])]
                    reply = await self.callback_reply(conv, last, button, cmd[1:])

            if reply.sender_id != self.peer.id or not reply.raw_text or reply.out:
                raise MenuMismatch
            if reply.chat_id != self.peer.id or reply.fwd_from or reply.via_bot_id:
                raise MenuMismatch
            if prohibited(reply.raw_text):
                raise MenuMismatch
            if button is not None and self.catalog:
                target = self.catalog.observe(reply)
                if not extract(cmd[1:], reply) or not self.catalog.associate(
                    screen, button, target
                ):
                    raise MenuMismatch
            if self.catalog and url:
                self.catalog.observe(reply, parent=sent.id)
            return reply

    async def callback_reply(self, conv, anchor, button, action):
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
            await press(
                "polygun", self.peer.id, "3", "dashboard", action, button, RULES
            )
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
