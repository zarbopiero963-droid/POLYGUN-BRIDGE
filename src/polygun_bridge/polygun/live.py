"""Owner-initiated read-only navigation. Never click by fuzzy text."""

import asyncio
import time

from telethon.errors import FloodWaitError

from polygun_bridge.parsers.messages import valid_market

from ..core.consultation import guard
from .catalog import MenuMismatch
from .navigation import direct_reply, navigate


class Reader:
    def __init__(self, client, peer, service, *, managed=False):
        self.managed = managed
        self.client, self.peer, self.service = client, peer, service
        self.lock = asyncio.Lock()
        self.wait_key = f"reader_until/polygun/{service.owner_id}"
        self.until = float(
            service.db.get_setting(
                self.wait_key, service.db.get_setting("reader_until", "0")
            )
        )

    def check(self):
        if self.managed:
            guard.get()()
        state = self.service.status()
        if (
            not state["running"]
            or state["paused"]
            or state["emergency_stop"]
            or time.time() < self.until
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
                self.until = time.time() + exc.seconds
                self.service.db.set_setting(self.wait_key, str(self.until))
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
                AND julianday(m.received_at)>=julianday('now','-1 hour')""",
                    (request,),
                ).fetchone()
                if not row:
                    raise MenuMismatch
                url = row[0]
            if not valid_market(url):
                raise MenuMismatch
        elif args or cmd not in ("/markets", "/balance", "/portfolio", "/orders"):
            raise MenuMismatch
        async with self.client.conversation(self.peer, timeout=18) as conv:
            if url:
                self.check()
                if request:
                    with db._conn:
                        changed = db.execute(
                            """UPDATE requests SET state='in_progress'
                               WHERE id=? AND state='queued' AND message_id IN
                               (SELECT m.id FROM messages m JOIN sources s ON m.source_id=s.id
                                WHERE s.enabled=1 AND julianday(m.received_at)>=julianday('now','-1 hour'))""",
                            (request,),
                        )
                        if changed.rowcount != 1:
                            raise MenuMismatch
                try:
                    sent = await conv.send_message(url, link_preview=False)
                    reply = await conv.get_response(sent)
                    direct_reply(reply, self.peer.id, sent.id)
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
                await navigate(self.client, conv, self.peer, cmd[1:], self.check)
                self.check()
                self._record(None, cmd, None)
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
