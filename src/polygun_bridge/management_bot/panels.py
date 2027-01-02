"""Navigation for local information, diagnostics and non-privileged maintenance."""

import asyncio
import json
import re
import time
from pathlib import Path

from ..providers.configurable import Passive, checked, identity, install
from ..security import snapshots
from .layout import HOME, PANELS


def candidate():
    path = Path("/opt/polygun-bridge/candidate.sha")
    try:
        s = path.lstat()
        if (
            path.is_file()
            and not path.is_symlink()
            and s.st_uid == 0
            and not s.st_mode & 0o022
            and s.st_size <= 41
        ):
            sha = path.read_text().strip()
            if re.fullmatch("[a-f0-9]{40}", sha):
                return sha
    except (OSError, UnicodeError):
        pass
    return "non verificabile"


class Panels:
    def listing(self, title, items, n, route, extra=()):
        links = list(extra) + items[n * 10 : n * 10 + 10]
        if n:
            links.append(("◀️ Precedente", *route, n - 1))
        if (n + 1) * 10 < len(items):
            links.append(("Successiva ▶️", *route, n + 1))
        return self.page(
            f"{title} · pagina {n + 1}/{max(1, (len(items) + 9) // 10)}"
            + ("" if items else " · nessun elemento"),
            links,
        )

    def dashboard(self):
        state = self.router.service.status()
        label = (
            "🚨 emergenza"
            if state["emergency_stop"]
            else "🔴 fermo"
            if not state["running"]
            else "⏸️ in pausa"
            if state["paused"]
            else "🟢 attivo"
        )
        slots = self.reg.slots if self.reg else {}
        online = (
            f"{sum(s.connected for s in slots.values())}/{len(slots)}"
            if self.reg
            else "n/d"
        )
        active = sum(s["enabled"] for s in self.router.sources.list_all())
        total = self.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        self.parent = ("home",)
        return self.page(
            f"🤖 POLYGUN-BRIDGE\n{label}\nProvider connessi {online}\nFonti attive {active}\nSegnali ricevuti (registrati) {total}",
            HOME,
            root=True,
        )

    async def panels(self, a, *args):
        r = self.router
        reg = self.reg
        if a == "home":
            return self.dashboard()
        if a in PANELS:
            self.parent = (a,)
            title = next(x[0] for x in HOME if x[1] == a)
            if a == "providers":
                title += "\n" + self.cmd("/connections")
            if a == "settings":
                title += (
                    "\n"
                    + self.db.get_setting("menu_language", "it")
                    + " · "
                    + str(r.thresholds())
                )
            return self.page(title, PANELS[a], root=True, width=1)
        if a == "security":
            return self.page(
                "Solo proprietario in privato · sessione 300 s · callback remoti non verificati bloccati\n"
                + self.cmd("/status"),
                [("Sblocca", "confirm", "Sbloccare in pausa?", "cmd", "/clear")],
            )
        if a == "system":
            waits = (
                "\n".join(
                    f"{k} · attesa obbligatoria {max(0, int(s.mandatory - time.time() + 0.999))} s"
                    for k, s in reg.slots.items()
                )
                if reg
                else "n/d"
            )
            return self.page(
                time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
                + "\n"
                + self.cmd("/system")
                + "\n"
                + self.cmd("/connections")
                + "\n"
                + waits
                + "\n"
                + str(r.thresholds()),
                [
                    ("Aggiorna", "system"),
                    ("RAM minima", "ask", "threshold", "1–1000000 MB", "min_ram_mb"),
                    ("Disco minimo", "ask", "threshold", "1–1000000 MB", "min_disk_mb"),
                ],
            )
        if a == "backup":
            return self.page(
                self.cmd("/backup")
                + "\nRipristino in copia isolata e sospesa. Attivazione locale a servizio fermo. Custodire separatamente snapshots.key e catalog.key.",
                [
                    (
                        "Crea backup",
                        "confirm",
                        "Creare copia permanente cifrata del database?",
                        "snapshot",
                    ),
                    ("Elenco e ripristino", "archives", 0),
                    (
                        "Prova ripristino",
                        "confirm",
                        "Copia temporanea da eliminare dopo la prova?",
                        "roundtrip",
                    ),
                    ("Aggiorna", "backup"),
                ],
            )
        if a == "snapshot":
            name = await asyncio.to_thread(snapshots.create, self.db.path)
            return self.page(
                "Backup permanente creato · " + name, [("Elenco", "archives", 0)]
            )
        if a == "archives":
            return self.listing(
                "Copie permanenti UTC",
                [
                    (
                        name,
                        "confirm",
                        f"Ripristinare {name} in una directory isolata?",
                        "stage",
                        name,
                    )
                    for name in snapshots.listing(self.db.path)
                ],
                args[0],
                ("archives",),
            )
        if a == "stage":
            result = await asyncio.to_thread(snapshots.stage, self.db.path, args[0])
            return self.page(
                "Copia sospesa verificata in snapshots/"
                + result
                + "/bridge.db · database live invariato",
                [],
            )
        if a in ("updates", "preflight"):
            text = (
                self.cmd("/updates")
                + "\nCandidato locale amministrativo · "
                + candidate()
                + "\nRollback e attivazione richiedono un amministratore locale. Nessuna esecuzione remota."
            )
            if a == "preflight":
                return self.page(
                    text
                    + "\n"
                    + args[0]
                    + " · SQLite integro "
                    + str(self.db.integrity_ok())
                    + " · seguire docs/OPERATIONS.md a servizio fermo.",
                    [("Aggiorna", "updates")],
                )
            return self.page(
                text,
                [("Aggiorna", "updates"), ("Diagnostica", "system")]
                + [
                    (
                        x,
                        "confirm",
                        "Verificare i prerequisiti locali senza modificare il servizio?",
                        "preflight",
                        x,
                    )
                    for x in ("Aggiornamento", "Rollback")
                ],
            )
        if a == "history":
            self.parent = ("history",)
            return self.page(
                "Cronologia · filtra per tipo",
                [
                    (x, "records", kind, 0)
                    for x, kind in [
                        ("Segnali", "all"),
                        ("Esiti e rifiuti", "errors"),
                        ("Consultazioni", "reads"),
                    ]
                ]
                + [
                    ("Segnale per ID", "ask", "lookup", "ID del segnale"),
                    (
                        "Schermate e modifiche",
                        "browse",
                        reg.selected if reg else None,
                        "menus",
                        0,
                        1,
                    ),
                ],
                back=("home",),
            )
        if a == "lookup":
            return await self.run("detail", int(args[0]))
        if a == "records":
            kind, n, *snapshot = args
            key = reg.selected if reg and kind == "reads" else None
            if kind == "reads" and not key:
                return self.page("Seleziona un provider", [])
            if snapshot and snapshot[0] != key:
                raise PermissionError
            if key:
                query = "SELECT id,action,state FROM consultations WHERE provider=? AND account=? AND id<=? ORDER BY id DESC LIMIT 11 OFFSET ?"
                params = reg.scope(key)
            else:
                query = "SELECT id,reason,state FROM requests WHERE (?='all' OR state!='queued') AND id<=? ORDER BY id DESC LIMIT 11 OFFSET ?"
                params = (kind,)
            rows = self.db.execute(
                query, (*params, snapshot[1] if snapshot else 2**63 - 1, n * 10)
            ).fetchall()
            anchor = snapshot[1] if snapshot else rows[0][0] if rows else 0
            items = [
                (f"{i} · {act} · {state}", "receipt", key, i)
                if key
                else (f"{i} · {act}", "detail", i)
                for i, act, state in rows[:10]
            ]
            if n:
                items.append(("◀️ Precedente", "records", kind, n - 1, key, anchor))
            if len(rows) > 10:
                items.append(("Successiva ▶️", "records", kind, n + 1, key, anchor))
            return self.page(
                f"Cronologia · {kind} · pagina {n + 1}"
                + ("" if rows else " · nessun elemento"),
                items,
            )
        if a == "receipt":
            key, i = args
            if key != reg.selected:
                raise PermissionError
            row = self.db.execute(
                "SELECT action,state,request_id,retry_of FROM consultations WHERE provider=? AND account=? AND id=?",
                (*reg.scope(key), i),
            ).fetchone()
            return self.page(
                f"{key} · #{i} · {row[0]} · {row[1]} · segnale {row[2]} · precedente {row[3]}",
                [("Segnale", "detail", row[2])] if row[2] else [],
            )
        if a == "browse":
            key, cmd, i, n = args
            if not key or reg.selected != key:
                return self.page("Seleziona un provider", [])
            body = self.cmd(f"/{cmd} " + (f"{i} " if i else "") + str(n))
            items = [
                (f"{op} {sid}", "browse", key, op, int(sid), 1)
                for op, sid in dict.fromkeys(
                    re.findall(r"/(screen|changes) ([1-9][0-9]*)", body)
                )
                if (op, int(sid)) != (cmd, i)
            ]
            if n > 1:
                items.append(("◀️ Precedente", "browse", key, cmd, i, n - 1))
            if body.endswith("\nAltra pagina"):
                items.append(("Successiva ▶️", "browse", key, cmd, i, n + 1))
            return self.page(f"Pagina {n}\n" + body, items)
        if a == "pick":
            op = args[0]
            return self.listing(
                self.cmd("/connections"),
                [(k, "picked", op, k) for k in reg.slots] if reg else [],
                args[1] if len(args) > 1 else 0,
                ("pick", op),
            )
        if a == "picked":
            op, key = args
            if op in ("on", "off"):
                return self.confirm(f"{key} · {op}?", "manage", key, op)
            if op == "bind":
                return await self.sources("list", ("provider", key))
            if op == "catalog":
                return await self.run("catalog", key, 1)
            if op == "probe":
                slot = reg.slots[key]
                if reg.paused(key) or reg.stopped:
                    return self.page(
                        "Test sospeso · provider disabilitato",
                        [("Dettaglio", "provider", key)],
                    )
                await reg.connect(key)
                status = "Connessione non verificata"
                adapter = slot.adapter
                if (
                    slot.connected
                    and not slot.task
                    and not reg._waiting(slot)
                    and getattr(adapter, "username", None)
                ):
                    peer = adapter.manifest.telegram_id
                    await checked(
                        self.db,
                        peer,
                        lambda: identity(reg.client, adapter.username, peer),
                        slot.timeout,
                    )
                    status = "Identità Telegram verificata"
                return self.page(
                    status + "\n" + self.cmd("/connections"),
                    [("Dettaglio", "provider", key)],
                )
            if op == "diagnose":
                return await self.run("system")
            if op == "mapping" and isinstance(reg.slots[key].adapter, Passive):
                return await self.run("proofs", key, 0)
            return await self.run("provider", key)
        if a in ("proofs", "proof", "revert"):
            key, n = args
            path = f"proof/{self.owner}/{key}/"
            if a == "proofs":
                rows = self.db.execute(
                    "SELECT key FROM settings WHERE key GLOB ? ORDER BY CAST(substr(key,?) AS INTEGER) DESC",
                    (path + "*", len(path) + 1),
                )
                return self.listing(
                    key + " · " + reg.slots[key].adapter.manifest.mapping,
                    [
                        (f"v{x}", "proof", key, x)
                        for x in (int(row[0].split("/")[-1]) for row in rows)
                    ],
                    n,
                    ("proofs", key),
                    [("Modifica", "provider", key)],
                )
            proof = json.loads(self.db.get_setting(path + str(n)))
            cfg = proof["profile"]
            if cfg["key"] != key or cfg["version"] != n:
                raise ValueError
            if a == "proof":
                return self.confirm(
                    f"{key} v{n} · {cfg['labels']}\nRiverificare e ripristinare in pausa come nuova versione?",
                    "revert",
                    key,
                    n,
                )
            await install(
                reg,
                self.bot_id,
                key,
                cfg["username"],
                cfg["peer"],
                proof["action"],
                cfg["labels"][proof["action"]],
                restore_labels=cfg["labels"],
            )
            return await self.run("provider", key)
