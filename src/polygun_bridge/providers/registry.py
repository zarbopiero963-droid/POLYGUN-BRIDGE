"""One owner, independent adapter lifecycles and scoped receipts."""

import asyncio
import json
import logging
import re
import time
from dataclasses import dataclass
from decimal import Decimal

from ..core.consultation import guard
from ..mapping import READ_KINDS, normalize, save
from ..models import Freshness
from ..parsers.messages import valid_market
from ..security.access import assert_owner
from ..security.inline import prohibited
from ..sources.profiles import allowed_scope
from .base import Adapter, Result, State
from .recovery import Failure, classify, deadline, mandatory_until
from .screens import page


@dataclass
class Slot:
    adapter: Adapter
    timeout: float
    connected: bool = False
    task: asyncio.Task | None = None
    denied: bool = False
    permanent: bool = False
    mandatory: float = 0
    connecting: asyncio.Task | None = None
    closing: asyncio.Task | None = None
    resources: bool = False
    close_failed: bool = False
    failures: int = 0
    retry_at: float = 0
    reconnect: asyncio.Task | None = None


class Registry:
    def __init__(self, service):
        self.notify = None
        self.stopped = False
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
        if any(
            not re.fullmatch("view_[a-z0-9_]{1,24}", k) or prohibited(k)
            for k in m.views
        ):
            raise ValueError("unsafe view")
        if m.telegram_id is not None:
            if m.telegram_id in self.peer_ids or m.telegram_id in (
                777000,
                self.service.owner_id,
            ):
                raise ValueError("reserved Telegram identity")
            self.peer_ids.add(m.telegram_id)
        scope = self.scope(m.id)
        manifest = m.model_dump_json(exclude={"views"} if not m.views else set())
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
        timeout = float(self.db.get_setting(f"timeout/{m.id}", str(timeout)))
        if not 0 < timeout <= 120:
            raise ValueError
        slot = Slot(adapter, timeout)
        wait = self.db.get_setting(self._wait_key(m.id))
        if wait:
            slot.retry_at, slot.failures = json.loads(wait)
            slot.retry_at = deadline(slot.retry_at)
            if type(slot.failures) is not int or slot.failures < 0:
                raise ValueError("invalid failure count")
        self._waiting(slot)
        self.slots[m.id] = slot
        if not self.selected:
            self.selected = m.id

    def _wait_key(self, key):
        return f"reconnect/{key}/{self.service.owner_id}"

    def _save_wait(self, key, slot):
        self.db.set_setting(
            self._wait_key(key), json.dumps([slot.retry_at, slot.failures])
        )

    async def _report(self, event):
        if self.notify:
            await self.notify(event)

    def _schedule(self, key, slot, delay=None):
        slot.failures += 1
        slot.retry_at = max(
            slot.mandatory,
            time.time() + (delay or min(900, 30 * 2 ** min(slot.failures - 1, 5))),
        )
        self._save_wait(key, slot)

    async def _backoff(self, key, slot, delay=None):
        self._schedule(key, slot, delay)
        if slot.failures == 1:
            await self._report("provider_offline")

    def scope(self, key):
        return key, str(self.service.owner_id)

    def paused(self, key):
        return bool(
            self.db.execute(
                "SELECT paused FROM provider_accounts WHERE provider=? AND account=?",
                self.scope(key),
            ).fetchone()[0]
        )

    async def connect(self, key, *, manual=False):
        slot = self.slots[key]
        if slot.closing:
            await asyncio.shield(slot.closing)
        if self.stopped or self.paused(key) or slot.connected or slot.task:
            return
        if manual:
            # Only the local transient delay can be shortened.
            slot.retry_at = slot.mandatory
            slot.permanent = slot.denied = False
        if (
            slot.permanent
            or slot.denied
            or self._waiting(slot)
            or slot.retry_at > time.time()
        ):
            return
        if not slot.connecting or slot.connecting.done():
            slot.connecting = asyncio.create_task(self._connect(key, slot))
        task = slot.connecting
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            if asyncio.current_task().cancelling():
                raise
            # A concurrent off interrupted this provider's connection.
        finally:
            if slot.connecting is task and task.done():
                slot.connecting = None

    async def _release(self, slot):
        slot.connected = False
        if not slot.resources:
            return
        try:
            async with asyncio.timeout(min(slot.timeout, 5)):
                await slot.adapter.close()
        except Exception as exc:  # noqa: BLE001 - never disclose adapter exceptions
            slot.close_failed = True
            self._waiting(slot, exc)
            logging.getLogger("polygun_bridge").warning("adapter_close_failed")
        else:
            slot.resources = False
            slot.close_failed = False

    def _waiting(self, slot, exc=None):
        try:
            limit = mandatory_until(self.db, slot, self.service.owner_id, exc)
        except Exception as error:  # noqa: BLE001 - faulty deadline source must fail closed
            slot.connected = False
            if classify(error) in (Failure.TEMPORARY, Failure.UNKNOWN):
                self._schedule(slot.adapter.manifest.id, slot)
            else:
                slot.permanent = True
                slot.retry_at = 0
            return True
        if limit:
            slot.retry_at = max(slot.retry_at, limit)
            slot.connected = False
            return True
        return False

    async def _blocked(self, key, slot, kind):
        slot.denied = kind == Failure.AUTH
        slot.permanent = not slot.denied
        slot.retry_at = slot.failures = 0
        self._save_wait(key, slot)
        await self._report("auth_error" if slot.denied else "provider_offline")

    async def _connect(self, key, slot):
        slot.retry_at = 0
        for delay in (0, 1, 3):
            await asyncio.sleep(delay)
            if self.stopped or self.paused(key) or self._waiting(slot):
                return
            if slot.resources:
                await self._release(slot)
                if slot.close_failed:
                    await self._backoff(key, slot)
                    return
                if self._waiting(slot):
                    return
            slot.resources = True
            try:
                async with asyncio.timeout(slot.timeout):
                    await slot.adapter.connect()
            except Exception as exc:  # noqa: BLE001 - isolate transport errors
                kind = classify(exc)
                waiting = self._waiting(slot, exc)
                await self._release(slot)
                if kind in (Failure.AUTH, Failure.PERMANENT):
                    await self._blocked(key, slot, kind)
                    return
                if waiting or slot.mandatory:
                    if slot.mandatory:
                        await self._report("flood_wait")
                    return
                if slot.close_failed or kind == Failure.UNKNOWN:
                    break
            else:
                slot.connected = not (self.paused(key) or self.stopped or slot.closing)
                if slot.connected and slot.failures:
                    slot.failures = 0
                    self._save_wait(key, slot)
                    await self._report("provider_recovered")
                return
        await self._backoff(key, slot)

    def retry_due(self):
        status = self.service.status()
        if (
            self.stopped
            or not status["running"]
            or status["paused"]
            or status["emergency_stop"]
        ):
            return
        for key, slot in self.slots.items():
            if (
                self.db.get_setting(f"auto_reconnect/{key}", "on") == "on"
                and slot.retry_at
                and slot.retry_at <= time.time()
                and not slot.denied
                and not slot.permanent
                and not slot.task
                and not slot.closing
                and (not slot.reconnect or slot.reconnect.done())
                and not self.paused(key)
            ):
                slot.reconnect = asyncio.create_task(self.connect(key))

    def _stop(self, slot):
        slot.connected = False
        if slot.closing:
            return
        pending = [
            task
            for task in (slot.connecting, slot.task, slot.reconnect)
            if task and not task.done()
        ]
        for task in pending:
            task.cancel()

        async def drain():
            try:
                await asyncio.gather(*pending, return_exceptions=True)
                await self._release(slot)
            finally:
                slot.closing = None

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(drain())
        else:
            slot.closing = loop.create_task(drain())

    async def set_enabled(self, actor, key, enabled):
        self.control(actor, ["on" if enabled else "off", key])
        if enabled:
            await self.connect(key, manual=True)
        elif self.slots[key].closing:
            await asyncio.shield(self.slots[key].closing)
        return self.control(actor, [])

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
        self.stopped = True
        for slot in self.slots.values():
            self._stop(slot)
        tasks = [s.closing for s in self.slots.values() if s.closing]
        tasks.extend(t for t in getattr(self, "starting", ()) if not t.done())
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
            if ("/" + k in READ_KINDS or k in slot.adapter.manifest.views)
            and v.state in (State.YES, State.PARTIAL)
            and v.evidence
            and not (buttons and v.requires_argument)
        }

    def catalog_page(self, actor, number=1):
        assert_owner(actor, self.service.owner_id)
        if self.selected not in self.slots:
            return "Nessun provider selezionato"
        return page(self.db, self.scope(self.selected), number)

    async def manage(self, actor, args):
        if len(args) == 2 and args[0] in ("on", "off"):
            return await self.set_enabled(actor, args[1], args[0] == "on")
        return self.control(actor, args)

    def control(self, actor, args):
        assert_owner(actor, self.service.owner_id)
        if args:
            if self.stopped:
                raise PermissionError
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
                    self._stop(slot)
            else:
                raise ValueError
        return (
            "/providers select|off|on ID\n"
            + "\n".join(
                f"{'*' if k == self.selected else '-'} {k} {('chiusura fallita' if s.close_failed else 'pausa' if self.paused(k) else 'connesso' if s.connected else 'offline')}"
                + (
                    f" · nuovo tentativo tra {max(0, int(s.retry_at - time.time()))} s"
                    if s.retry_at and not self.paused(k)
                    else " · identità rifiutata"
                    if s.denied
                    else " · verifica configurazione"
                    if s.permanent
                    else ""
                )
                for k, s in self.slots.items()
            )
            + ("\nConfigurazione incompleta" if self.unavailable else "")
        )

    def _scope_check(self, key, source_id, raw):
        if source_id is not None and not allowed_scope(
            self.db, source_id, json.loads(raw), self.scope(key)
        ):
            raise PermissionError("wrong signal scope")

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
        row = self.db.execute(
            """SELECT s.id,e.payload_json FROM consultations c
            LEFT JOIN requests r ON r.id=c.request_id
            LEFT JOIN messages m ON m.id=r.message_id
            LEFT JOIN sources s ON s.id=m.source_id LEFT JOIN extracted e ON e.message_id=m.id
            WHERE c.id=? AND c.provider=? AND c.account=? AND c.state='pending'
            AND (c.request_id IS NULL OR (s.enabled=1 AND (r.state='queued' OR (r.state='suspended' AND r.reason='unverified_market'))
            AND (json_type(e.payload_json,'$.expires') IS NULL OR julianday(json_extract(e.payload_json,'$.expires'))>julianday('now'))
            AND julianday(m.received_at)>=julianday('now','-1 hour')))""",
            (receipt, *self.scope(key)),
        ).fetchone()
        if not row:
            raise PermissionError
        self._scope_check(key, *row)

    async def _read(self, key, receipt, action, arg):
        token = guard.set(lambda: self._active(key, receipt))
        try:
            self._active(key, receipt)
            return await self.slots[key].adapter.read(action, arg)
        finally:
            guard.reset(token)

    async def consult(self, actor, text, *, confirmed_signal=False):
        assert_owner(actor, self.service.owner_id)
        cmd, *args = text.split()
        key = self.selected
        previous = None
        if cmd == "/retry":
            if len(args) != 1 or not args[0].isascii() or not args[0].isdecimal():
                raise ValueError("use /retry CONSULTATION_ID")
            previous = int(args[0])
            row = self.db.execute(
                """SELECT request_id FROM consultations
                WHERE id=? AND provider=? AND account=? AND action='/markets'
                AND request_id IS NOT NULL AND state IN ('suspended','unknown')
                AND NOT EXISTS (SELECT 1 FROM consultations WHERE retry_of=?)""",
                (previous, *self.scope(key), previous),
            ).fetchone()
            if not row:
                raise PermissionError("not retryable")
            cmd, args = "/markets", [str(row[0])]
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
        if self._waiting(slot):
            raise PermissionError("provider waiting")
        arg = args[0] if args else None
        request = None
        if not arg and slot.adapter.manifest.capabilities[cmd[1:]].requires_argument:
            raise ValueError("market URL or request ID required")
        if arg and arg.isdecimal():
            request = int(arg)
            row = self.db.execute(
                """SELECT e.payload_json,s.id,r.state FROM requests r JOIN messages m ON m.id=r.message_id
            JOIN sources s ON s.id=m.source_id JOIN extracted e ON e.message_id=m.id
            WHERE r.id=? AND s.enabled=1 AND (r.state='queued' OR (r.state='suspended' AND r.reason='unverified_market')) AND (json_type(e.payload_json,'$.expires') IS NULL OR julianday(json_extract(e.payload_json,'$.expires'))>julianday('now'))
            AND julianday(m.received_at)>=julianday('now','-1 hour')""",
                (request,),
            ).fetchone()
            if not row or not row[0]:
                raise ValueError
            self._scope_check(key, row[1], row[0])
            if row[2] == "suspended" and not (confirmed_signal or previous):
                raise PermissionError("confirm signal")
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
                "INSERT INTO consultations(provider,account,request_id,action,state,retry_of) VALUES(?,?,?,?,'pending',?)",
                (*scope, request, cmd, previous),
            ).lastrowid
        state = "suspended"
        try:
            slot.task = asyncio.create_task(self._read(key, receipt, cmd[1:], arg))
            async with asyncio.timeout(slot.timeout):
                result = Result.model_validate(await slot.task)
            self._active(key, receipt)
            if result.freshness not in (None, Freshness.RECENT):
                state = "unknown"
                return (
                    f"Risposta non verificata. Messaggio {result.freshness.value}. "
                    "Nessun dato registrato. Aggiorna la schermata nella chat del provider."
                )
            if result.state == "changed":
                state = "unknown"
                with self.db._conn:
                    self.db.execute(
                        "INSERT INTO events(level,code,detail) VALUES('warning','menu_unverified',?)",
                        (key,),
                    )
                return "Risposta non verificata. Controlla la schermata con /inline."
            if result.state == "correlated":
                state = "correlated"
                if cmd == "/markets":
                    return (
                        "Risposta correlata al messaggio. Mercato o selezione non verificati. "
                        "Nessun valore economico attribuito. Controlla la chat del provider."
                    )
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
                    expected="/" + slot.adapter.manifest.views.get(cmd[1:], cmd[1:]),
                )
                state = "received"
                values = normalize(result.payload).model_dump(
                    mode="json", exclude_none=True, exclude_unset=True
                )
                lines = [f"{key} · {cmd}"] + [
                    f"{name}: {value}" for name, value in values.items()
                ]
                if result.freshness == Freshness.RECENT:
                    lines.insert(
                        1,
                        "Messaggio recente alla lettura. Valori della schermata, senza conferma in tempo reale.",
                    )
                return "\n".join(lines)
            state = "unknown"
            return "Risposta non verificata. Controlla la chat originale."
        except Exception as exc:
            # Reconnect only the transport. Local guard failures and invalid
            # responses must not trigger authentication resets or replays.
            kind = classify(exc)
            if self._waiting(slot, exc):
                if slot.mandatory:
                    await self._report("flood_wait")
            elif kind == Failure.TEMPORARY or (
                kind == Failure.AUTH and not isinstance(exc, PermissionError)
            ):
                self._stop(slot)
                await asyncio.shield(slot.closing)
                if not self.stopped and not self.paused(key):
                    if kind == Failure.AUTH:
                        await self._blocked(key, slot, kind)
                    else:
                        await self._backoff(key, slot, 5)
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
        if (
            self.stopped
            or not status["running"]
            or status["paused"]
            or status["emergency_stop"]
        ):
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
                    if catalog.observe(message):
                        return catalog.event
                except (ValueError, TypeError, AttributeError, OverflowError):
                    with self.db._conn:
                        self.db.execute(
                            "INSERT INTO events(level,code,detail) VALUES('warning','invalid_markup',?)",
                            (key,),
                        )

    def cancel(self):
        for slot in self.slots.values():
            if slot.task:
                slot.task.cancel()
