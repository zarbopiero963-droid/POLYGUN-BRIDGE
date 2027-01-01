"""Owner-initiated read-only navigation. Never click by fuzzy text."""

import asyncio

from telethon.errors import FloodWaitError

from polygun_bridge.parsers.messages import valid_market

from ..core.consultation import guard
from ..security.inline import input_prompt, prohibited, sensitive
from .catalog import MenuMismatch
from .navigation import direct_reply, incoming, navigate
from .response import market_links
from .wait import check_wait, defer


class MarketMismatch(MenuMismatch):
    """The direct Telegram reply is verified, but its links are ambiguous."""


class Reader:
    def __init__(self, client, peer, service, *, managed=False, catalog=None):
        self.catalog = catalog
        self.managed = managed
        self.client, self.peer, self.service = client, peer, service
        self.lock = asyncio.Lock()

    def check(self):
        if self.managed:
            guard.get()()
        check_wait(self.service.db, self.peer.id)
        state = self.service.status()
        if not state["running"] or state["paused"] or state["emergency_stop"]:
            raise MenuMismatch

    async def consult(self, actor, command, *, visible=False):
        from polygun_bridge.security.access import assert_owner

        assert_owner(actor, self.service.owner_id)
        if self.lock.locked():
            raise MenuMismatch
        async with self.lock:
            self.check()
            try:
                async with asyncio.timeout(25):
                    if visible:
                        if command not in (
                            "/markets",
                            "/balance",
                            "/portfolio",
                            "/orders",
                        ):
                            raise MenuMismatch
                        messages = await self.client.get_messages(self.peer, limit=1)
                        self.check()
                        if not messages:
                            raise MenuMismatch
                        incoming(messages[0], self.peer.id)
                        if self.catalog:
                            self.catalog.observe(messages[0])
                        return messages[0]
                    return await self.read(command)
            except FloodWaitError as exc:
                defer(self.service.db, self.peer.id, exc)
                raise MenuMismatch from None

    async def read(self, command):
        cmd, *args = command.split()
        db = self.service.db
        request = None
        url = None
        if cmd == "/markets" and args:
            (url,) = args
            if url.isdecimal() and not self.managed:
                request = int(url)
                row = db.execute(
                    """SELECT json_extract(e.payload_json,'$.url'),m.received_at FROM requests r
                JOIN messages m ON m.id=r.message_id JOIN sources s ON s.id=m.source_id
                JOIN extracted e ON e.message_id=m.id WHERE r.id=? AND r.state='queued' AND s.enabled=1
                AND (json_type(e.payload_json,'$.expires') IS NULL OR julianday(json_extract(e.payload_json,'$.expires'))>julianday('now'))
            AND julianday(m.received_at)>=julianday('now','-1 hour')""",
                    (request,),
                ).fetchone()
                if not row:
                    raise MenuMismatch
                url = row[0]
            if not valid_market(url) or prohibited(url) or sensitive(url):
                raise MenuMismatch
        elif args or cmd not in ("/markets", "/balance", "/portfolio", "/orders"):
            raise MenuMismatch
        async with self.client.conversation(self.peer, timeout=18) as conv:
            if url:
                self.check()
                recent = await self.client.get_messages(self.peer, limit=1)
                if recent:
                    context = recent[0]
                    incoming(context, self.peer.id)
                    if (
                        input_prompt(context)
                        or prohibited(context.raw_text or "")
                        or sensitive(context.raw_text or "")
                    ):
                        raise MenuMismatch
                self.check()
                if request:
                    with db._conn:
                        changed = db.execute(
                            """UPDATE requests SET state='in_progress'
                               WHERE id=? AND state='queued' AND message_id IN
                               (SELECT m.id FROM messages m JOIN sources s ON m.source_id=s.id
                                JOIN extracted e ON e.message_id=m.id WHERE s.enabled=1 AND (json_type(e.payload_json,'$.expires') IS NULL OR julianday(json_extract(e.payload_json,'$.expires'))>julianday('now'))
            AND julianday(m.received_at)>=julianday('now','-1 hour'))""",
                            (request,),
                        )
                        if changed.rowcount != 1:
                            raise MenuMismatch
                try:
                    sent = await conv.send_message(url, link_preview=False)
                    reply = await conv.get_response(sent)
                    direct_reply(reply, self.peer.id, sent.id)
                    self.check()
                    if self.catalog:
                        self.catalog.observe(reply, parent=sent.id)
                    links = market_links(reply)
                    if links and links != [url]:
                        self.check()
                        raise MarketMismatch
                    self.check()
                    self._record(request, cmd, url)
                except BaseException:
                    if request:
                        with db._conn:
                            db.execute(
                                "UPDATE requests SET state='suspended' WHERE id=? AND state='in_progress'",
                                (request,),
                            )
                    raise
            else:
                reply = await navigate(
                    self.client, conv, self.peer, cmd[1:], self.check, self.catalog
                )
                self.check()
                self._record(None, cmd, None)
        if self.managed:
            return reply
        return "Messaggio ricevuto. Verifica il contenuto nella chat privata PolyGun."

    def _record(self, request, cmd, url):
        if self.managed:
            return  # The registry owns provider-scoped receipts.
        db = self.service.db
        with db._conn:
            if request:
                changed = db.execute(
                    """UPDATE requests SET state='received' WHERE id=? AND state='in_progress'
                       AND message_id IN (SELECT m.id FROM messages m JOIN sources s
                       ON m.source_id=s.id WHERE s.enabled=1)""",
                    (request,),
                )
                if changed.rowcount != 1:
                    raise MenuMismatch
            # Metadata only. Never copy arbitrary wallet responses to the bot.
            db.execute(
                "INSERT INTO polygun_responses(request_id,kind,body) VALUES(?,?, '')",
                (request, cmd),
            )
            if url:
                db.execute("INSERT INTO markets(url,raw_text) VALUES(?, '')", (url,))
