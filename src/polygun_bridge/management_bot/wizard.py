"""Private staged edits. Shared rules are resolved at intake, not copied into sources."""

import json
import time
from copy import deepcopy

from ..providers.configurable import source_identity
from ..signals.contract import Policy
from ..sources.profiles import FORMATS, library, resolve, safe_name, save_profile

STEPS = [
    ("language", "Lingua", ("auto", "it", "en")),
    ("format", "Formato", FORMATS),
    ("prefix", "Prefisso facoltativo", None),
    ("template", "Parser condiviso (prevale su lingua, formato e filtri locali)", None),
    ("provider", "Provider · account proprietario", None),
    ("ttl", "Validità in secondi · 1–3600", None),
    ("dedup", "Duplicati", ("exact", "semantic")),
    ("notify", "Notifiche", ("Sì", "No")),
]


def blank():
    return {"format": "auto", "policy": Policy().model_dump(mode="json")}


class Wizard:
    def names(self):
        return [
            r[0][8:]
            for r in self.db.execute(
                "SELECT key FROM settings WHERE key GLOB 'library/*' ORDER BY key"
            )
        ]

    def revisions(self):
        return self.db.execute(
            "SELECT id,new_value FROM settings_history WHERE key=? ORDER BY id DESC",
            ("library/" + self.lib,),
        ).fetchall()

    async def wizard(self, action, *args):
        r = self.router
        if action == "name":
            self.flow = {
                "name": safe_name(args[0]),
                "data": blank(),
                "until": time.monotonic() + 300,
            }
            return self.ask(
                "identity", "ID Telegram numerico del canale, gruppo o chat"
            )
        if action == "identity":
            chat = str(int(args[0]))
            kind = await source_identity(self.reg, chat, self.bot_id)
            old = r.sources.get(chat)
            if old and (
                not self.db.get_setting(f"removed/{old['id']}") or old["kind"] != kind
            ):
                raise ValueError
            self.flow.update(chat=chat, kind=kind, index=0)
            return await self.wizard("step")
        if action in ("step", "choose", "insert", "hold", "abandon"):
            flow = self.flow
            if action == "abandon":
                self.flow = None
                return await self.run("sources")
            if not flow or time.monotonic() > flow["until"]:
                self.flow = None
                return self.page("Procedura scaduta", [])
            if action == "hold":
                return self.page(
                    "Bozza sospesa per il tempo residuo (massimo 5 minuti)",
                    [("Riprendi procedura", "step"), ("Annulla", "abandon")],
                )
            draft = flow["data"]
            data = draft["policy"]
            if action == "choose":
                key = STEPS[flow["index"]][0]
                value = args[0]
                if key == "format":
                    draft[key] = value
                else:
                    if key == "notify":
                        value = value == "Sì"
                    if key == "ttl":
                        value = int(value)
                    patch = {key: value}
                    if key == "provider":
                        patch["account"] = str(self.owner) if value else None
                    draft["policy"] = Policy.model_validate(data | patch).model_dump(
                        mode="json"
                    )
                    data = draft["policy"]
                flow["index"] += 1
            if action == "insert":
                chat = flow["chat"]
                if flow["index"] != len(STEPS) or flow["kind"] != await source_identity(
                    self.reg, chat, self.bot_id
                ):
                    raise PermissionError
                with self.db._conn:
                    row = r.sources.get(chat)
                    if row:
                        if (
                            not self.db.get_setting(f"removed/{row['id']}")
                            or row["kind"] != flow["kind"]
                        ):
                            raise ValueError
                        self.db.execute(
                            "DELETE FROM settings WHERE key=?",
                            (f"removed/{row['id']}",),
                        )
                        self.db.execute(
                            "UPDATE sources SET enabled=0,name=? WHERE id=?",
                            (flow["name"], row["id"]),
                        )
                    else:
                        self.db.execute(
                            "INSERT INTO sources(telegram_id,kind,name,message_format,enabled) VALUES(?,?,?,'auto',0)",
                            (chat, flow["kind"], flow["name"]),
                        )
                    save_profile(r, r.sources.get(chat), draft)
                self.flow = None
                if r.notify:
                    await r.notify("source_added")
                return await self.sources("source", chat)
            if flow["index"] == len(STEPS):
                fmt, p = resolve(self.db, draft)
                return self.page(
                    f"Creare sospesa · {flow['name']} · {flow['chat']} · {flow['kind']}\n{fmt} · {p.language} · {p.prefix} · {p.template} · {p.provider}/{p.account} · {p.ttl}s · {p.dedup} · avvisi {p.notify}",
                    [("Conferma", "insert"), ("Annulla", "abandon")],
                )
            key, title, options = STEPS[flow["index"]]
            if key == "provider":
                options = list(self.reg.slots)
            if key == "template":
                options = self.names()
            items = [(x, "choose", x) for x in options or ()]
            if key in ("prefix", "template", "provider"):
                items.append(("Nessuno", "choose", None))
            if key == "ttl":
                items.append(("3600", "choose", 3600))
            page = self.listing(
                f"{flow['name']} · {flow['kind']} verificato · {title}",
                items,
                args[0] if action == "step" and args else 0,
                ("step",),
                [("Sospendi procedura", "hold"), ("Annulla", "abandon")],
            )
            if key in ("prefix", "ttl"):
                self.pending = ("choose",)
            return page
        if action == "libname":
            self.lib = safe_name(args[0])
            if library(self.db, self.lib):
                raise ValueError
            self.original = None
            self.draft = blank()
            return self.page(
                "Formato iniziale",
                [(x, "first", x) for x in FORMATS] + [("Colonne", "option", "columns")],
            )
        if action == "first":
            self.draft["format"] = args[0]
            return self.ask(
                "sample",
                "Esempio senza dati riservati · scegli Modifica per campi, alias e filtri",
            )
        if action == "libraries":
            op = args[0]
            return self.listing(
                "Parser condivisi",
                [(x, "openlib", x, op) for x in self.names()],
                args[1] if len(args) > 1 else 0,
                ("libraries", op),
            )
        if action == "openlib":
            self.lib, op = args
            self.original = library(self.db, self.lib)
            self.draft = deepcopy(self.original)
            if op == "sample":
                return self.ask("sample", "Esempio senza dati riservati")
            if op == "fields":
                return await self.sources("option", "fields")
            if op == "save":
                return self.confirm("Salvare una nuova revisione condivisa?", "save")
            return await self.sources(op)
        if action == "list":
            op = args[0]
            rows = [
                s
                for s in r.sources.list_all()
                if not self.db.get_setting(f"removed/{s['id']}")
            ]
            return self.listing(
                "Fonti · account proprietario",
                [
                    (
                        f"{'✓' if s['enabled'] else '–'} {s['name'][:38]} · {s['telegram_id']} · {json.loads(self.db.get_setting('signals/' + str(s['id']), '{}')).get('provider') or 'libero'}",
                        "selected",
                        s["telegram_id"],
                        op,
                    )
                    for s in rows
                ],
                args[1] if len(args) > 1 else 0,
                ("list", op),
            )
        if action == "selected":
            self.chat, op = args
            self.lib = None
            if op == "delete":
                return self.confirm("Eliminare conservando lo storico?", "remove")
            if op == "pause":
                return self.confirm("Sospendere la fonte?", "toggle", "off")
            if op in ("source", "edit"):
                return await self.sources(op, self.chat)
            await self.sources("edit", self.chat)
            if op == "test":
                return self.ask("sample", "Esempio da verificare")
            key, value = op
            await self.sources("set", key, value)
            return self.confirm(f"Associare {value} alla fonte {self.chat}?", "save")
