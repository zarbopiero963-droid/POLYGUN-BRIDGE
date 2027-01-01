"""One owner, independent adapter lifecycles and scoped receipts."""

import asyncio
import json
from dataclasses import dataclass
from decimal import Decimal

from ..core.consultation import guard
from ..mapping import READ_KINDS, save
from ..parsers.messages import valid_market
from ..security.access import assert_owner
from .base import Adapter, Result, State


@dataclass
class Slot:
    adapter: Adapter
    timeout: float
    connected: bool = False
    task: asyncio.Task | None = None
    denied: bool = False
    connecting: asyncio.Task | None = None


class Registry:
    def __init__(self, service):
        self.service = service
        self.db = service.db
        self.slots = {}
        self.unavailable = set()
        self.peer_ids = set()
        self.selected = self.db.get_setting(f"selected_provider/{service.owner_id}")

    def register(self, adapter: Adapter, timeout=30):
        m = adapter.manifest
        if m.id == "polycopy" or m.id in self.slots or not 0 < timeout <= 120:
            raise ValueError
        if m.telegram_id is not None:
            if m.telegram_id in self.peer_ids or m.telegram_id in (
                777000,
                self.service.owner_id,
            ):
                raise ValueError("reserved Telegram identity")
            self.peer_ids.add(m.telegram_id)
        scope = self.scope(m.id)
        manifest = m.model_dump_json()
        with self.db._conn:
            self.db.execute(
                "INSERT OR IGNORE INTO provider_accounts(provider,account) VALUES(?,?)",
                scope,
            )
            self.db.execute(
                "INSERT OR IGNORE INTO mappings(provider,account,version,manifest) VALUES(?,?,?,?)",
                (*scope, m.mapping, manifest),
            )
            if (
                self.db.execute(
                    "SELECT manifest FROM mappings WHERE provider=? AND account=? AND version=?",
                    (*scope, m.mapping),
                ).fetchone()[0]
                != manifest
            ):
                raise ValueError("mapping version conflict")
        self.slots[m.id] = Slot(adapter, timeout)
        if not self.selected:
            self.selected = m.id

    def scope(self, key):
        return key, str(self.service.owner_id)

    def paused(self, key):
        return bool(
            self.db.execute(
                "SELECT paused FROM provider_accounts WHERE provider=? AND account=?",
                self.scope(key),
            ).fetchone()[0]
        )

    async def connect(self, key):
        slot = self.slots[key]
        if self.paused(key) or slot.connected:
            return
        if slot.connecting:
            await asyncio.shield(slot.connecting)
            return
        slot.connecting = asyncio.create_task(self._connect(key, slot))
        try:
            await slot.connecting
        finally:
            slot.connecting = None

    async def _connect(self, key, slot):
        slot.denied = False
        for delay in (0, 1, 3):
            try:
                await asyncio.sleep(delay)
                if self.paused(key):
                    return
                async with asyncio.timeout(slot.timeout):
                    await slot.adapter.connect()
                slot.connected = not self.paused(key)
                return
            except (ConnectionError, TimeoutError):
                continue
            except PermissionError:
                slot.denied = True
                return
            except Exception:  # noqa: BLE001 - keep other providers available
                return

    async def start(self):
        pending = {asyncio.create_task(self.connect(k)) for k in self.slots}
        self.starting = pending.copy()
        while pending:
            done, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            await asyncio.gather(*done)
            if any(slot.connected for slot in self.slots.values()):
                return
        if not self.slots or all(s.denied for s in self.slots.values()):
            raise PermissionError("no trusted provider")

    async def shutdown(self):
        tasks = list(getattr(self, "starting", ()))
        for slot in self.slots.values():
            tasks.extend(t for t in (slot.task, slot.connecting) if t)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def actions(self, *, buttons=False):
        slot = self.slots.get(self.selected)
        status = self.service.status()
        if status["paused"] or status["emergency_stop"] or not status["running"]:
            return set()
        if not slot or not slot.connected or self.paused(self.selected):
            return set()
        return {
            "/" + k
            for k, v in slot.adapter.manifest.capabilities.items()
            if "/" + k in READ_KINDS
            and v.state in (State.YES, State.PARTIAL)
            and v.evidence
            and not (buttons and v.requires_argument)
        }

    def control(self, actor, args):
        assert_owner(actor, self.service.owner_id)
        if args:
            op, key = args
            slot = self.slots[key]
            if op == "select":
                self.db.set_setting(f"selected_provider/{actor}", key)
                self.selected = key
            elif op in ("off", "on"):
                with self.db._conn:
                    self.db.execute(
                        "UPDATE provider_accounts SET paused=? WHERE provider=? AND account=?",
                        (int(op == "off"), *self.scope(key)),
                    )
                if op == "off":
                    slot.connected = False
                    if slot.connecting:
                        slot.connecting.cancel()
                    if slot.task:
                        slot.task.cancel()
            else:
                raise ValueError
        return (
            "/providers select|off|on ID\n"
            + "\n".join(
                f"{'*' if k == self.selected else '-'} {k} {('pausa' if self.paused(k) else 'connesso' if s.connected else 'offline')}"
                for k, s in self.slots.items()
            )
            + ("\nConfigurazione incompleta" if self.unavailable else "")
        )

    def _active(self, key, receipt):
        current = self.service.status()
        if (
            not current["running"]
            or current["paused"]
            or current["emergency_stop"]
            or self.paused(key)
            or not self.slots[key].connected
        ):
            raise PermissionError
        if not self.db.execute(
            """SELECT 1 FROM consultations c
            LEFT JOIN requests r ON r.id=c.request_id
            LEFT JOIN messages m ON m.id=r.message_id
            LEFT JOIN sources s ON s.id=m.source_id
            WHERE c.id=? AND c.provider=? AND c.account=? AND c.state='pending'
            AND (c.request_id IS NULL OR (s.enabled=1 AND r.state='queued'
            AND julianday(m.received_at)>=julianday('now','-1 hour')))""",
            (receipt, *self.scope(key)),
        ).fetchone():
            raise PermissionError

    async def _read(self, key, receipt, action, arg):
        token = guard.set(lambda: self._active(key, receipt))
        try:
            self._active(key, receipt)
            return await self.slots[key].adapter.read(action, arg)
        finally:
            guard.reset(token)

    async def consult(self, actor, text):
        assert_owner(actor, self.service.owner_id)
        cmd, *args = text.split()
        key = self.selected
        status = self.service.status()
        if (
            cmd not in self.actions()
            or not status["running"]
            or status["paused"]
            or status["emergency_stop"]
        ):
            raise PermissionError
        slot = self.slots[key]
        if slot.task or (args and (len(args) != 1 or cmd != "/markets")):
            raise ValueError
        arg = args[0] if args else None
        request = None
        if not arg and slot.adapter.manifest.capabilities[cmd[1:]].requires_argument:
            raise ValueError("market URL or request ID required")
        if arg and arg.isdecimal():
            request = int(arg)
            row = self.db.execute(
                """SELECT e.payload_json FROM requests r JOIN messages m ON m.id=r.message_id
            JOIN sources s ON s.id=m.source_id JOIN extracted e ON e.message_id=m.id
            WHERE r.id=? AND s.enabled=1 AND r.state='queued' AND julianday(m.received_at)>=julianday('now','-1 hour')""",
                (request,),
            ).fetchone()
            if not row or not row[0]:
                raise ValueError
            fields = json.loads(row[0], parse_float=Decimal)
            amount = fields.get("amount")
            minimum = slot.adapter.manifest.minimum
            if amount is not None and minimum and Decimal(amount) < Decimal(minimum):
                raise ValueError("provider minimum")
            arg = fields["url"]
        if arg is not None and not valid_market(arg):
            raise ValueError("invalid market link")
        scope = self.scope(key)
        with self.db._conn:
            receipt = self.db.execute(
                "INSERT INTO consultations(provider,account,request_id,action,state) VALUES(?,?,?,?,'pending')",
                (*scope, request, cmd),
            ).lastrowid
        state = "suspended"
        try:
            slot.task = asyncio.create_task(self._read(key, receipt, cmd[1:], arg))
            async with asyncio.timeout(slot.timeout):
                result = Result.model_validate(await slot.task)
            self._active(key, receipt)
            if result.state == "correlated":
                state = "correlated"
                return (
                    "Risposta correlata. Verifica il contenuto nella chat del provider."
                )
            if result.state == "received":
                if not result.payload:
                    raise ValueError("missing payload")
                save(
                    self.db,
                    scope,
                    result.payload,
                    slot.adapter.manifest.mapping,
                    expected=cmd,
                )
                state = "received"
                return "Dati validati e registrati."
            state = "unknown"
            return "Risposta non verificata. Controlla la chat originale."
        except (ConnectionError, TimeoutError):
            slot.connected = False
            raise
        finally:
            slot.task = None
            with self.db._conn:
                self.db.execute(
                    "UPDATE consultations SET state=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND state='pending'",
                    (state, receipt),
                )

    def cancel(self):
        for slot in self.slots.values():
            if slot.task:
                slot.task.cancel()
