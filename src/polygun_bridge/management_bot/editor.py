"""Private source and parser editor. No source example is persisted by preview."""

import json
from copy import deepcopy
from datetime import UTC, datetime

from ..parsers.signals import fields, parse
from ..providers.configurable import source_identity
from ..queue.intake import restricted
from ..signals.contract import FIELDS, LABELS, Policy
from ..sources.profiles import (
    FORMATS,
    SHARED,
    library,
    profile,
    resolve,
    safe_name,
    save_profile,
    versions,
)
from .wizard import Wizard

OPTIONS = {
    "format": FORMATS,
    "language": ("it", "en", "auto"),
    "dedup": ("exact", "semantic"),
    "order": ("market", "limit", None),
    "precedence": ("message", "reject"),
    "notify": (True, False),
}
EDITOR = {
    "Formato": "format",
    "Crea da esempio": "columns",
    "Lingua": "language",
    "Filtro sport": "sport",
    "Prefisso": "prefix",
    "Validità (s)": "ttl",
    "Duplicati": "dedup",
    "Avvisi": "notify",
    "Importo USD": "amount",
    "Ordine": "order",
    "Prezzo massimo": "max_price",
    "Conflitti": "precedence",
    "Alias selezione": "aliases",
    "Associa campo": "fields",
    "Provider/account": "provider",
}


class Editor(Wizard):
    async def sources(self, action, *args):
        r = self.router
        page = await self.wizard(action, *args)
        if page:
            return page
        if action in ("source", "edit"):
            self.chat = args[0]
            self.lib = None
        row = None if self.lib else r.sources.get(self.chat)
        if not self.lib and (not row or self.db.get_setting(f"removed/{row['id']}")):
            raise ValueError
        if action == "source":
            fmt, active = resolve(self.db, profile(self.db, row))
            op = "off" if row["enabled"] else "on"
            return self.page(
                f"{row['name']} · {self.chat} · {row['kind']} · {fmt} · {active.template or 'locale'} · {active.provider or 'libero'}",
                [
                    ("Rinomina", "ask", "rename", "Nuovo nome"),
                    ("Test identità", "verify"),
                    ("Disabilita" if row["enabled"] else "Abilita", "toggle", op),
                    ("Editor parser", "edit", self.chat),
                    (
                        "Elimina",
                        "confirm",
                        "Rimuovere la fonte e conservare lo storico?",
                        "remove",
                    ),
                    ("Fonti", "sources"),
                ],
            )
        if action in ("verify", "toggle", "rename", "remove"):
            if action == "verify" or (action == "toggle" and args[0] == "on"):
                kind = await source_identity(self.reg, self.chat, self.bot_id)
                if kind != row["kind"]:
                    raise PermissionError
                if action == "verify":
                    return self.page(
                        "ID e tipo verificati · " + kind,
                        [("Fonte", "source", self.chat)],
                    )
            if action == "remove":
                r.sources.remove(self.chat)
                self.db.set_setting(f"removed/{row['id']}", "1")
                return await self.run("sources")
            if action == "rename":
                r.sources.rename(self.chat, safe_name(args[0]))
            else:
                r.sources.set_enabled(self.chat, args[0] == "on")
            return await self.sources("source", self.chat)
        if action == "edit":
            self.original = profile(self.db, row)
            self.draft = deepcopy(self.original)
        if action == "option":
            key = args[0]
            if key == "template":
                return self.listing(
                    "Parser condiviso",
                    [(x, "set", "template", x) for x in self.names()],
                    args[1] if len(args) > 1 else 0,
                    ("option", "template"),
                    [("Locale", "set", "template", None)],
                )
            if key == "columns":
                return self.page(
                    "Separatore delle colonne",
                    [
                        (
                            c,
                            "ask",
                            "template",
                            "Incolla un esempio senza dati riservati",
                            c,
                        )
                        for c in ("|", ",", ";", "·")
                    ],
                )
            if key in OPTIONS:
                return self.page(key, [(str(v), "set", key, v) for v in OPTIONS[key]])
            if key == "provider":
                return self.listing(
                    "Associa all'account proprietario",
                    [(k, "set", key, k) for k in self.reg.slots],
                    args[1] if len(args) > 1 else 0,
                    ("option", "provider"),
                    [("Nessun vincolo", "set", key, None)],
                )
            if key in ("fields", "aliases"):
                return self.ask(
                    "alias",
                    "Nome locale in minuscolo oppure - per azzerare la mappa",
                    key,
                )
            return self.ask("input", key + " · valore oppure - per cancellare", key)
        if action == "template":
            sep, example = args
            if restricted(example) or len(example) > 2048:
                raise ValueError
            parts = example.split(sep)
            if not 3 <= len(parts) <= len(FIELDS) or not all(v.strip() for v in parts):
                raise ValueError
            self.column_count = len(parts)
            self.column_names = []
            self.separator = sep
            return self.next_column()
        if action == "column":
            self.column_names.append(args[0])
            if len(self.column_names) < self.column_count:
                return self.next_column()
            data = self.draft["policy"] | {
                "columns": self.column_names,
                "separator": self.separator,
            }
            self.draft = {
                "format": "columns",
                "policy": Policy.model_validate(data).model_dump(mode="json"),
            }
            return self.ask(
                "sample",
                "Ripeti il messaggio per verificare la regola. Gli esempi non vengono conservati.",
            )
        if action == "alias":
            key, value = args
            if value != "-":
                names = FIELDS if key == "fields" else LABELS
                return self.page(
                    "Associa " + safe_name(value),
                    [
                        (n, "set", key, self.draft["policy"][key] | {value: n})
                        for n in sorted(names)
                    ],
                )
            action, args = "set", (key, {})
        if action == "input":
            key, value = args
            action, args = (
                "set",
                (key, int(value) if key == "ttl" else None if value == "-" else value),
            )
        if action == "set":
            key, value = args
            if key == "format":
                self.draft["format"] = value
            else:
                data = self.draft["policy"] | {key: value}
                if key == "provider":
                    data["account"] = str(self.owner) if value else None
                self.draft["policy"] = Policy.model_validate(data).model_dump(
                    mode="json"
                )
        if action == "sample":
            text = args[0]
            if restricted(text):
                raise ValueError
            fmt, p = resolve(self.db, self.draft)
            parsed = parse(text, fmt, p, datetime.now(UTC))
            result = parsed.reason
            if parsed.fields:
                raw = fields(text.strip()[len(p.prefix or "") :].strip(), fmt, p)
                result += (
                    "\nEstratti\n"
                    + show(raw)
                    + "\nNormalizzati\n"
                    + show(parsed.fields)
                )
            return self.page(
                result,
                [
                    ("Modifica", "draft"),
                    (
                        "Altro esempio",
                        "ask",
                        "sample",
                        "Messaggio di esempio senza dati riservati",
                    ),
                    ("Salva", "confirm", "Pubblicare questa versione?", "save"),
                ],
            )
        history = self.revisions() if self.lib else versions(self.db, row)
        version = history[0][0] if history else "—"
        diff = ""
        if action == "versions":
            return self.listing(
                f"Revisioni · attiva v{version}",
                [(f"v{x[0]}", "restore", x[0]) for x in history],
                args[0] if args else 0,
                ("versions",),
            )
        if action == "restore":
            self.draft = json.loads(next(x[1] for x in history if x[0] == args[0]))

            def flat(d):
                return d["policy"] | {"format": d["format"]}

            old = flat(self.original)
            diff = (
                f"Ripristino v{args[0]} · variazioni\n"
                + "\n".join(
                    f"{k}: {old.get(k)} → {v}"
                    for k, v in flat(self.draft).items()
                    if old.get(k) != v
                )
                + "\n"
            )
        if action == "save":
            if self.lib:
                if self.original != library(self.db, self.lib):
                    raise ValueError
                resolve(self.db, self.draft)
                self.db.set_setting("library/" + self.lib, json.dumps(self.draft))
                self.original = deepcopy(self.draft)
                return self.page(
                    f"{self.lib} · salvata v{self.revisions()[0][0]}",
                    [
                        ("Associa fonte", "list", ("template", self.lib)),
                        ("Modifica", "draft"),
                    ],
                )
            if self.original != profile(self.db, row):
                raise ValueError
            save_profile(r, row, self.draft)
            return await self.sources("source", self.chat)
        if action not in ("set", "draft", "edit", "restore"):
            raise ValueError
        return self.page(
            diff
            + f"Bozza · {self.lib or self.chat} · attiva v{version} · {resolve(self.db, self.draft)[0]}\n"
            + show(resolve(self.db, self.draft)[1].model_dump(mode="json")),
            [
                (k, "option", v)
                for k, v in EDITOR.items()
                if (
                    v in SHARED | {"format"}
                    if self.lib
                    else not self.draft["policy"].get("template")
                    or v not in SHARED | {"format"}
                )
            ]
            + ([] if self.lib else [("Parser condiviso", "option", "template")])
            + (
                [("Associa fonte", "list", ("template", self.lib))]
                if self.lib and self.original
                else []
            )
            + [
                (
                    "Prova esempio",
                    "ask",
                    "sample",
                    "Messaggio di esempio senza dati riservati",
                ),
                ("Versioni", "versions"),
                ("Salva", "confirm", "Salvare come nuova versione?", "save"),
                ("Annulla", "parsers")
                if self.lib
                else ("Annulla", "source", self.chat),
            ],
        )

    def next_column(self):
        return self.page(
            f"Colonna {len(self.column_names) + 1} di {self.column_count} · seleziona il campo",
            [
                (name, "column", name)
                for name in sorted(FIELDS - set(self.column_names))
            ],
        )


def show(values):
    return "\n".join(f"{k} = {v}" for k, v in values.items() if v is not None)
