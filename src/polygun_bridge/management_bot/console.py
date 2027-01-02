"""One private, expiring, single-use keyboard. Callback bytes never encode commands."""

import asyncio
import secrets
import time

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ..notifications.prefs import EVENTS
from ..providers.configurable import SHAPES, Passive, install
from ..security.access import assert_owner
from ..security.archive import verify_roundtrip
from .editor import Editor

HOME = [
    ("Avvia", "start"),
    ("Pausa", "cmd", "/pause"),
    ("Riprendi", "cmd", "/resume"),
    (
        "Stop controllato",
        "confirm",
        "Fermare la ricezione mantenendo il bot attivo?",
        "stop",
    ),
    ("Stop emergenza", "emergency"),
    ("Settings", "settings"),
    ("Fonti Telegram", "sources"),
    ("Parser", "parsers"),
    ("Provider", "providers"),
    ("Cronologia", "history"),
    ("Notifiche", "notifications"),
    ("Stato sistema", "cmd", "/system"),
    ("Backup e ripristino", "backup"),
]
EN = dict(
    zip(
        (x[0] for x in HOME),
        (
            "Start",
            "Pause",
            "Resume",
            "Controlled stop",
            "Emergency stop",
            "Settings",
            "Telegram sources",
            "Parser",
            "Providers",
            "History",
            "Notifications",
            "System",
            "Backup and restore",
        ),
        strict=True,
    )
)
EN.update(
    {
        "Conferma": "Confirm",
        "Annulla": "Cancel",
        "Salva": "Save",
        "Rinomina": "Rename",
        "Disabilita": "Disable",
        "Abilita": "Enable",
        "Elimina": "Remove",
        "Lingua": "Language",
        "Diagnostica": "Diagnostics",
        "Riconnessione": "Reconnect",
        "Aggiornamenti e rollback": "Updates and rollback",
        "Nuova fonte": "New source",
        "Nuovo provider": "New provider",
        "Indietro": "Back",
        "Avanti": "Next",
        "Prova esempio": "Test sample",
        "Versioni": "Versions",
        "Formato": "Format",
        "Seleziona": "Select",
    }
)


class Console(Editor):
    def __init__(self, router, reg, bot_id):
        self.router = router
        self.db = router.db
        self.reg = reg
        self.bot_id = bot_id
        self.owner = router.service.owner_id
        self.busy = False
        self.clear()

    def clear(self):
        self.buttons = {}
        self.pending = None
        self.until = 0

    def page(self, text, items):
        self.clear()
        self.until = time.monotonic() + 300
        keyboard = []
        lang = self.db.get_setting("menu_language", "it")
        for label, *route in [*items, ("Menu", "home")]:
            token = "ui:" + secrets.token_urlsafe(12)
            self.buttons[token] = tuple(route)
            keyboard.append(
                InlineKeyboardButton(
                    text=EN.get(label, label) if lang == "en" else label,
                    callback_data=token,
                )
            )
        return text[:3900], InlineKeyboardMarkup(
            inline_keyboard=[keyboard[i : i + 2] for i in range(0, len(keyboard), 2)]
        )

    def pages(self, items, page, action):
        shown = items[page * 10 : page * 10 + 10]
        if page:
            shown.append(("Indietro", action, page - 1))
        if (page + 1) * 10 < len(items):
            shown.append(("Avanti", action, page + 1))
        return shown

    def ask(self, action, label, *args):
        result = self.page(label, [])
        self.pending = (action, *args)
        return result

    def confirm(self, label, *route):
        return self.page(label, [("Conferma", *route), ("Annulla", "home")])

    async def dispatch(self, actor, *, token=None, text=None):
        assert_owner(actor, self.owner)
        if self.busy:
            return "Operazione in corso. /pause e /emergency restano disponibili.", None
        if token is not None:
            route = self.buttons.get(token)
        elif text is not None:
            route = (*self.pending, text.strip()) if self.pending else None
        else:
            route = ("home",)
        if not route or (route != ("home",) and time.monotonic() > self.until):
            return "Pannello scaduto. Riapri /menu.", None
        self.clear()
        self.busy = True
        try:
            return await self.run(*route)
        except Exception:  # noqa: BLE001 - never disclose provider exceptions or samples
            if self.db._conn.in_transaction:
                self.db._conn.rollback()
            return self.page(
                "Operazione rifiutata. Verifica valori, identità, disponibilità e attese.",
                [],
            )

        finally:
            self.busy = False

    def cmd(self, command):
        return self.router.handle(self.owner, command)

    async def run(self, action, *args):
        r = self.router
        reg = self.reg
        if action == "verify_command":
            from ..providers.configurable import source_identity

            parts = args[0].split()
            kind = await source_identity(reg, parts[2], self.bot_id)
            expected = (
                parts[3]
                if parts[1] == "add"
                else r.sources.get(str(int(parts[2])))["kind"]
            )
            if expected != kind:
                raise PermissionError
            return self.page(self.cmd(args[0]), [])
        if action == "home":
            return self.page("POLYGUN-BRIDGE", HOME)
        if action == "confirm":
            return self.confirm(*args)
        if action == "ask":
            return self.ask(*args)
        if action == "cmd":
            return self.page(self.cmd(args[0]), [])
        if action == "start":
            r.service.start(self.owner)
            return self.page(self.cmd("/status"), [("Riprendi", "cmd", "/resume")])
        if action == "stop":
            if reg:
                reg.cancel()
            r.service.controlled_stop(self.owner)
            return self.page(
                "Ricezione arrestata · bot attivo", [("Riprendi", "cmd", "/resume")]
            )
        if action == "emergency":
            result = self.cmd("/emergency")
            if r.notify:
                await r.notify("emergency_stop")
            return self.page(
                result, [("Sblocca", "confirm", "Sbloccare in pausa?", "cmd", "/clear")]
            )
        if action == "restart":
            self.cmd("/restart")
            return self.page("Riavvio richiesto", [])
        if action == "settings":
            return self.page(
                "Settings · timeout e riconnessione per provider",
                [
                    ("Timeout", "providers"),
                    ("Riconnessione", "providers"),
                    ("Notifiche", "notifications"),
                    ("Diagnostica", "cmd", "/system"),
                    ("Backup e ripristino", "backup"),
                    ("Aggiornamenti e rollback", "updates"),
                    ("Lingua", "language"),
                    ("RAM minima", "ask", "threshold", "MB minimi", "min_ram_mb"),
                    ("Disco minimo", "ask", "threshold", "MB minimi", "min_disk_mb"),
                    ("Sblocca", "confirm", "Sbloccare in pausa?", "cmd", "/clear"),
                ],
            )
        if action == "threshold":
            return self.page(self.cmd(f"/settings {args[0]} {int(args[1])}"), [])
        if action == "language":
            return self.page(
                "Lingua pulsanti",
                [("Italiano", "lang", "it"), ("English", "lang", "en")],
            )
        if action == "lang":
            self.db.set_setting("menu_language", args[0])
            return self.page("POLYGUN-BRIDGE", HOME)
        if action == "roundtrip":
            await asyncio.to_thread(verify_roundtrip, self.db.path)
            return self.page(
                "Backup e ripristino di prova riusciti. Copia temporanea eliminata.", []
            )
        if action == "backup":
            return self.page(
                self.cmd("/backup")
                + "\nRipristino locale a servizio e timer fermi. Verifica archivio, chiave e pausa secondo docs/OPERATIONS.md.",
                [
                    ("Aggiorna", "backup"),
                    (
                        "Prova ripristino",
                        "confirm",
                        "Verificare backup e ripristino su una copia temporanea?",
                        "roundtrip",
                    ),
                ],
            )
        if action == "updates":
            return self.page(
                self.cmd("/updates")
                + "\nStaging e attivazione locali. Rollback automatico su guasto durante la manutenzione. Vedi docs/OPERATIONS.md.",
                [("Aggiorna", "updates")],
            )
        if action == "notifications":
            if args:
                r.prefs.set_enabled(*args)
            return self.page(
                "Notifiche globali",
                [
                    (
                        ("✓ " if r.prefs.enabled(k) else "– ") + k,
                        "notifications",
                        k,
                        not r.prefs.enabled(k),
                    )
                    for k in EVENTS
                ],
            )
        if action == "history":
            rows = self.db.execute(
                "SELECT id,reason FROM requests ORDER BY id DESC LIMIT 20"
            )
            return self.page(
                "Cronologia",
                [("Consultazioni", "cmd", "/history"), ("Schermate", "cmd", "/menus")]
                + [(f"{i} · {reason}", "detail", i) for i, reason in rows],
            )
        if action == "detail":
            result = self.cmd(f"/signal {args[0]}")
            items = []
            if (
                reg
                and "/markets" in reg.actions()
                and result.startswith(
                    (
                        f"Segnale {args[0]} · unverified_market ·",
                        f"Richiesta {args[0]} · market_link",
                    )
                )
            ):
                items = [
                    (
                        "Consulta link",
                        "confirm",
                        f"Consultazione informativa con {reg.selected}. Il provider può ricevere solo il link. Continuare?",
                        "consult",
                        reg.selected,
                        args[0],
                    )
                ]
            return self.page(result, items)
        if action == "consult":
            key, ident = args
            if key != reg.selected or not self.cmd(f"/signal {ident}").startswith(
                (
                    f"Segnale {ident} · unverified_market ·",
                    f"Richiesta {ident} · market_link",
                )
            ):
                raise PermissionError
            result = await reg.consult(
                self.owner, f"/markets {ident}", confirmed_signal=True
            )
            return self.page(result, [("Riepilogo", "detail", ident)])
        if action == "providers":
            return self.page(
                self.cmd("/connections"),
                [
                    (
                        "Nuovo provider",
                        "ask",
                        "new_key",
                        "ID locale minuscolo del provider",
                    )
                ]
                + self.pages(
                    [(key, "provider", key) for key in reg.slots],
                    args[0] if args else 0,
                    "providers",
                ),
            )
        if action == "new_key":
            from ..sources.profiles import safe_name

            safe_name(args[0])
            self.key = args[0]
            return self.ask("username", "Username pubblico del bot, senza @")
        if action == "username":
            from ..sources.profiles import safe_name

            self.username = safe_name(args[0])
            return self.ask("peer", "ID Telegram numerico del bot")
        if action == "peer":
            self.peer = int(args[0])
            return self.mapping()
        if action == "label":
            self.capability = args[0]
            return self.ask(
                "evidence",
                "Inserisci la sola etichetta della riga visibile nel bot. Formato richiesto «Etichetta: URL» o «Etichetta: 5 USD».",
            )
        if action == "evidence":
            return self.confirm(
                f"Verificare @{self.username} ({self.peer}) per {self.capability} e salvare disabilitato?",
                "install",
                args[0],
            )
        if action == "install":
            await install(
                reg,
                self.bot_id,
                self.key,
                self.username,
                self.peer,
                self.capability,
                args[0],
            )
            return await self.run("provider", self.key)
        if action == "provider":
            key = args[0]
            slot = reg.slots[key]
            adapter = slot.adapter
            auto = self.db.get_setting("auto_reconnect/" + key, "on")
            state = "on" if reg.paused(key) else "off"
            items = [
                ("Seleziona", "manage", key, "select"),
                (
                    "Abilita" if state == "on" else "Disabilita",
                    "confirm",
                    f"{state} · {key}?",
                    "manage",
                    key,
                    state,
                ),
                ("Timeout", "ask", "timeout", "Secondi da 1 a 120", key),
                ("Riconnessione " + auto, "auto", key, "off" if auto == "on" else "on"),
                ("Diagnostica", "cmd", "/connections"),
                ("Associa fonte", "parsers"),
            ]
            if isinstance(adapter, Passive) and reg.paused(key):
                items.append(("Nuova versione mapping", "change", key))
            if reg.selected == key:
                items.extend(
                    [("Catalogo", "catalog", key, 1), ("Capacità", "capabilities", key)]
                )
                items.extend(
                    [
                        ("Test " + c, "read", key, c)
                        for c in sorted(reg.actions(buttons=True))
                    ]
                )
                if "/markets" in reg.actions():
                    items.append(("Test da segnale", "history"))
            return self.page(
                f"{key} · mapping {adapter.manifest.mapping} · timeout {slot.timeout:g}s · "
                + ", ".join(adapter.manifest.formats),
                items,
            )
        if action == "change":
            a = reg.slots[args[0]].adapter
            self.key, self.username, self.peer = (
                args[0],
                a.username,
                a.manifest.telegram_id,
            )
            return self.mapping()
        if action == "manage":
            key, op = args
            await reg.manage(self.owner, [op, key])
            return await self.run("provider", key)
        if action == "timeout":
            key, seconds = args
            value = int(seconds)
            if not 1 <= value <= 120:
                raise ValueError
            self.db.set_setting("timeout/" + key, str(value))
            reg.slots[key].timeout = value
            return await self.run("provider", key)
        if action == "auto":
            self.db.set_setting("auto_reconnect/" + args[0], args[1])
            return await self.run("provider", args[0])
        if action in ("read", "capabilities", "catalog"):
            if reg.selected != args[0]:
                raise PermissionError
            if action == "read":
                return self.page(await reg.consult(self.owner, args[1]), [])
            if action == "capabilities":
                return self.page(self.cmd("/capabilities"), [])
            key, n = args
            items = [("Indietro", "catalog", key, n - 1)] if n > 1 else []
            if self.cmd(f"/inline {n + 1}") != "Nessuna osservazione":
                items.append(("Avanti", "catalog", key, n + 1))
            return self.page(self.cmd(f"/inline {n}"), items)
        return await self.sources(action, *args)

    def mapping(self):
        return self.page(
            "Scegli una lettura passiva", [(k, "label", k) for k in SHAPES]
        )
