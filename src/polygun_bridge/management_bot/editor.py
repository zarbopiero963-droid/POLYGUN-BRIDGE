"""Private source and parser editor. No source example is persisted by preview."""

import json
from copy import deepcopy
from datetime import UTC, datetime

from ..parsers.signals import fields, parse
from ..providers.configurable import source_identity
from ..queue.intake import restricted
from ..signals.contract import FIELDS, LABELS, Policy
from ..sources.profiles import FORMATS, profile, safe_name, save_profile, versions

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


class Editor:
    async def sources(self, action, *args):
        r = self.router
        if action in ("sources", "parsers"):
            page = args[0] if args else 0
            rows = [
                s
                for s in r.sources.list_all()
                if not self.db.get_setting(f"removed/{s['id']}")
            ]
            return self.page(
                "Fonti · scegli una fonte",
                [("Nuova fonte", "ask", "identity", "ID Telegram numerico della fonte")]
                + self.pages(
                    [
                        (
                            f"{'✓' if s['enabled'] else '–'} {s['name'][:38]} · {s['telegram_id']}",
                            "edit" if action == "parsers" else "source",
                            s["telegram_id"],
                        )
                        for s in rows
                    ],
                    page,
                    action,
                ),
            )
        if action == "identity":
            self.chat = str(int(args[0]))
            self.kind = await source_identity(self.reg, self.chat, self.bot_id)
            old = r.sources.get(self.chat)
            if old and not self.db.get_setting(f"removed/{old['id']}"):
                return await self.sources("source", self.chat)
            return self.ask(
                "create", f"{self.chat} · {self.kind} verificato. Scegli un nome"
            )
        if action == "create":
            return self.confirm(
                "Creare fonte sospesa " + self.chat + "?", "insert", safe_name(args[0])
            )
        if action == "insert":
            if self.kind != await source_identity(self.reg, self.chat, self.bot_id):
                raise PermissionError
            row = r.sources.get(self.chat)
            if row:
                if (
                    not self.db.get_setting(f"removed/{row['id']}")
                    or row["kind"] != self.kind
                ):
                    raise ValueError
                with self.db._conn:
                    self.db.execute(
                        "DELETE FROM settings WHERE key=?", (f"removed/{row['id']}",)
                    )
                    self.db.execute(
                        "UPDATE sources SET name=?,enabled=0 WHERE id=?",
                        (args[0], row["id"]),
                    )
            else:
                r.sources.add(self.chat, self.kind, args[0], enabled=False)
            if r.notify:
                await r.notify("source_added")
            return await self.sources("source", self.chat)
        if action in ("source", "edit"):
            self.chat = args[0]
        row = r.sources.get(self.chat)
        if not row or self.db.get_setting(f"removed/{row['id']}"):
            raise ValueError
        if action == "source":
            op = "off" if row["enabled"] else "on"
            return self.page(
                f"{row['name']} · {self.chat} · {row['kind']} · {row['message_format']}",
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
                return await self.sources("sources")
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
                return self.page(
                    "Associa all'account proprietario",
                    [(k, "set", key, k) for k in self.reg.slots]
                    + [("Nessun vincolo", "set", key, None)],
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
            fmt = self.draft["format"]
            p = Policy.model_validate(self.draft["policy"])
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
        if action == "versions":
            return self.page(
                "Revisioni · scegli per anteprima",
                self.pages(
                    [(f"v{x[0]}", "restore", x[0]) for x in versions(self.db, row)],
                    args[0] if args else 0,
                    "versions",
                ),
            )
        if action == "restore":
            self.draft = json.loads(
                next(x[1] for x in versions(self.db, row) if x[0] == args[0])
            )
        if action == "save":
            if self.original != profile(self.db, row):
                raise ValueError
            save_profile(r, row, self.draft)
            return await self.sources("source", self.chat)
        if action not in ("set", "draft", "edit", "restore"):
            raise ValueError
        return self.page(
            f"Bozza · {self.chat} · {self.draft['format']}\n"
            + show(self.draft["policy"]),
            [(k, "option", v) for k, v in EDITOR.items()]
            + [
                (
                    "Prova esempio",
                    "ask",
                    "sample",
                    "Messaggio di esempio senza dati riservati",
                ),
                ("Versioni", "versions"),
                ("Salva", "confirm", "Salvare come nuova versione?", "save"),
                ("Annulla", "source", self.chat),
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
