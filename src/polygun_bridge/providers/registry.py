"""One owner, independent adapter lifecycles and scoped receipts."""

import asyncio
import re
import time
from dataclasses import dataclass
from decimal import Decimal

from ..mapping import normalize, save
from ..security.access import assert_owner
from ..security.inline import prohibited
from .base import Adapter, Result, State
from .screens import page


@dataclass
class Slot:
    adapter: Adapter
    timeout: float
    connected: bool = False
    task: asyncio.Task | None = None
    reconnect: asyncio.Task | None = None
    retry_at: float = 0
    failures: int = 0


class Registry:
    def __init__(self, service):
        self.notify = None
        self.service = service
        self.db = service.db
        self.slots = {}
        self.unavailable = set()
        self.selected = self.db.get_setting(f"selected_provider/{service.owner_id}")

    def register(self, adapter: Adapter, timeout=30):
        m = adapter.manifest
        if any(
            not re.fullmatch("view_[a-z0-9_]{1,24}", k) or prohibited(k)
            for k in m.views
        ):
            raise ValueError("unsafe view")
        if m.id in self.slots or not 0 < timeout <= 120:
            raise ValueError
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
        if self.paused(key) or slot.connected or slot.retry_at > time.time():
            return
        for delay in (0, 1, 3):
            try:
                await asyncio.sleep(delay)
                if self.paused(key):
                    return
                async with asyncio.timeout(slot.timeout):
                    await slot.adapter.connect()
                slot.connected = not self.paused(key)
                recovered = slot.failures > 0
                slot.retry_at = slot.failures = 0
                if recovered and slot.connected and self.notify:
                    await self.notify("provider_recovered")
                return
            except (ConnectionError, TimeoutError):
                continue
            except PermissionError:
                if self.notify:
                    await self.notify("auth_error")
                return
            except Exception:  # noqa: BLE001 - isolate adapter failures without logging provider data
                deadline = getattr(slot.adapter, "retry_at", lambda: 0)()
                slot.retry_at = deadline if deadline > time.time() else 0
                slot.failures += 1
                if self.notify:
                    await self.notify(
                        "flood_wait" if slot.retry_at else "provider_offline"
                    )
                return
        slot.failures += 1
        slot.retry_at = time.time() + min(900, 30 * 2 ** min(slot.failures - 1, 5))
        if self.notify and slot.failures == 1:
            await self.notify("provider_offline")

    def retry_due(self):
        for key, slot in self.slots.items():
            if (
                slot.retry_at
                and slot.retry_at <= time.time()
                and not self.paused(key)
                and (not slot.reconnect or slot.reconnect.done())
            ):
                slot.retry_at = 0
                self.schedule(key)

    def actions(self):
        slot = self.slots.get(self.selected)
        status = self.service.status()
        if status["paused"] or status["emergency_stop"] or not status["running"]:
            return set()
        if not slot or not slot.connected or self.paused(self.selected):
            return set()
        return {
            "/" + k
            for k, v in slot.adapter.manifest.capabilities.items()
            if (
                k in ("markets", "balance", "portfolio", "orders")
                or k in slot.adapter.manifest.views
            )
            and v.state in (State.YES, State.PARTIAL)
            and v.evidence
        }

    def catalog_page(self, actor, number=1):
        assert_owner(actor, self.service.owner_id)
        if self.selected not in self.slots:
            return "Nessun provider selezionato"
        return page(self.db, self.scope(self.selected), number)

    def schedule(self, key):
        slot = self.slots[key]
        if not slot.reconnect or slot.reconnect.done():
            slot.reconnect = asyncio.create_task(self.connect(key))
        return slot.reconnect

    async def manage(self, actor, args):
        result = self.control(actor, args)
        if args and args[0] == "on":
            await asyncio.shield(self.slots[args[1]].reconnect)
            return self.control(actor, [])
        return result

    def control(self, actor, args):
        assert_owner(actor, self.service.owner_id)
        if args:
            op, key = args
            slot = self.slots[key]
            if op == "select":
                self.db.set_setting(f"selected_provider/{actor}", key)
                self.selected = key
            elif op in ("off", "on"):
                if op == "on":
                    try:
                        asyncio.get_running_loop()
                    except RuntimeError as exc:
                        raise ValueError("use async manage") from exc
                with self.db._conn:
                    self.db.execute(
                        "UPDATE provider_accounts SET paused=? WHERE provider=? AND account=?",
                        (int(op == "off"), *self.scope(key)),
                    )
                if op == "on":
                    slot.retry_at = getattr(slot.adapter, "retry_at", lambda: 0)()
                    self.schedule(key)
                else:
                    slot.retry_at = 0
                    if slot.reconnect and not slot.reconnect.done():
                        slot.reconnect.cancel()
                        slot.reconnect = None
                    slot.connected = False
                    if slot.task:
                        slot.task.cancel()
            else:
                raise ValueError
        return (
            "/providers select|off|on ID\n"
            + "\n".join(
                f"{'*' if k == self.selected else '-'} {k} {('pausa' if self.paused(k) else 'connesso' if s.connected else 'offline')}"
                + (
                    f" · nuovo tentativo tra {max(0, int(s.retry_at - time.time()))} s"
                    if s.retry_at
                    else ""
                )
                for k, s in self.slots.items()
            )
            + ("\nConfigurazione incompleta" if self.unavailable else "")
        )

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
        if arg and arg.isdecimal():
            request = int(arg)
            row = self.db.execute(
                """SELECT json_extract(e.payload_json,'$.url'),json_extract(e.payload_json,'$.amount') FROM requests r JOIN messages m ON m.id=r.message_id
            JOIN sources s ON s.id=m.source_id JOIN extracted e ON e.message_id=m.id
            WHERE r.id=? AND s.enabled=1 AND r.state='queued' AND julianday(m.received_at)>=julianday('now','-1 hour')""",
                (request,),
            ).fetchone()
            if not row or not row[0]:
                raise ValueError
            minimum = slot.adapter.manifest.minimum
            if (
                row[1] is not None
                and minimum
                and Decimal(str(row[1])) < Decimal(minimum)
            ):
                raise ValueError("provider minimum")
            arg = row[0]
        scope = self.scope(key)
        with self.db._conn:
            receipt = self.db.execute(
                "INSERT INTO consultations(provider,account,request_id,action,state) VALUES(?,?,?,?,'pending')",
                (*scope, request, cmd),
            ).lastrowid
        state = "suspended"
        try:
            slot.task = asyncio.create_task(slot.adapter.read(cmd[1:], arg))
            async with asyncio.timeout(slot.timeout):
                result = Result.model_validate(await slot.task)
            current = self.service.status()
            if current["paused"] or current["emergency_stop"] or self.paused(key):
                raise PermissionError
            if result.state == "received" and result.payload:
                save(
                    self.db,
                    scope,
                    result.payload,
                    slot.adapter.manifest.mapping,
                    expected="/" + slot.adapter.manifest.views.get(cmd[1:], cmd[1:]),
                )
                state = "received"
                values = normalize(result.payload).model_dump(
                    mode="json", exclude_none=True
                )
                return (
                    key
                    + " · "
                    + cmd
                    + "\n"
                    + "\n".join(f"{k}: {v}" for k, v in values.items())
                )
            deadline = getattr(slot.adapter, "retry_at", lambda: 0)()
            if deadline > time.time():
                slot.connected = False
                slot.retry_at = deadline
                slot.failures += 1
                if self.notify:
                    await self.notify("flood_wait")
                return "Provider temporaneamente sospeso per limite Telegram."
            state = "unknown"
            if result.state == "changed":
                with self.db._conn:
                    self.db.execute(
                        "INSERT INTO events(level,code,detail) VALUES('warning','menu_unverified',?)",
                        (key,),
                    )
                return "Risposta non verificata. Apri manualmente la schermata informativa e ripeti la lettura. Vedi /inline."
            return "Risposta non verificata. Controlla la chat originale."
        except (ConnectionError, TimeoutError) as error:
            slot.connected = False
            slot.failures += 1
            self.schedule(key)
            if self.notify:
                await self.notify(
                    "timeout"
                    if isinstance(error, TimeoutError)
                    else "telegram_disconnect"
                )
            raise
        finally:
            slot.task = None
            with self.db._conn:
                self.db.execute(
                    "UPDATE consultations SET state=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND state='pending'",
                    (state, receipt),
                )

    def observe(self, message):
        status = self.service.status()
        if not status["running"] or status["paused"] or status["emergency_stop"]:
            return
        for key, slot in self.slots.items():
            if (
                slot.adapter.manifest.telegram_id != message.chat_id
                or not slot.connected
                or self.paused(key)
            ):
                continue
            catalog = getattr(slot.adapter, "catalog", None)
            if catalog:
                try:
                    sid = catalog.observe(message)
                    if sid and catalog.event:
                        return catalog.event
                except (ValueError, TypeError, AttributeError):
                    with self.db._conn:
                        self.db.execute(
                            "INSERT INTO events(level,code,detail) VALUES('warning','invalid_markup',?)",
                            (key,),
                        )

    def cancel(self):
        for slot in self.slots.values():
            if slot.task:
                slot.task.cancel()
