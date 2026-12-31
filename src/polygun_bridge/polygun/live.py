"""Owner-initiated read-only navigation. Never click by fuzzy text."""

import asyncio
import time

from telethon.errors import FloodWaitError

from polygun_bridge.parsers.messages import valid_market

from .catalog import INFO_ACTIONS, MenuMismatch, DOCUMENTED_BUTTONS
from ..mapping import menu_status


class Reader:
    def __init__(self, client, peer, service):
        self.client, self.peer, self.service = client, peer, service
        self.lock = asyncio.Lock()
        self.until = 0

    def check(self):
        state = self.service.status()
        if (
            not state["running"]
            or state["paused"]
            or state["emergency_stop"]
            or time.monotonic() < self.until
        ):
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
                self.until = time.monotonic() + exc.seconds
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
            else:
                last = (await self.client.get_messages(self.peer, limit=1))[0]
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
                await buttons[labels.index(INFO_ACTIONS[cmd[1:]])].click()
                reply = await conv.get_response(last.id)
            if reply.sender_id != self.peer.id or not reply.raw_text or reply.out:
                raise MenuMismatch
            return None
