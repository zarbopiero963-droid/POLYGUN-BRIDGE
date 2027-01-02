"""One private, expiring, single-use keyboard. Callback bytes never encode commands."""

import asyncio
import secrets
import time

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ..notifications.prefs import EVENTS
from ..providers.configurable import SHAPES, Passive, install
from ..providers.screens import page as catalog_page
from ..security.access import assert_owner
from ..security.archive import verify_roundtrip
from .editor import Editor
from .layout import HOME, PANELS
from .panels import Panels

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
            "Updates",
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


class Console(Editor, Panels):
    def __init__(self, router, reg, bot_id):
        self.router = router
        self.db = router.db
        self.reg = reg
        self.bot_id = bot_id
        self.owner = router.service.owner_id
        self.busy = False
        self.flow = self.lib = None
        self.parent = ("home",)
        self.clear()

    def clear(self):
        self.buttons = {}
        self.pending = None
        self.until = 0

    def page(self, text, items, *, root=False, width=2, back=None):
        self.clear()
        self.until = time.monotonic() + 300
        keyboard = []
        lang = self.db.get_setting("menu_language", "it")
        nav = (
            []
            if root
            else [
                ("⬅️ Indietro", *(back or self.parent)),
                ("🏠 Menu principale", "home"),
            ]
        )
        for label, *route in [*items, *nav]:
            token = "ui:" + secrets.token_urlsafe(12)
            self.buttons[token] = tuple(route)
            keyboard.append(
                InlineKeyboardButton(
                    text=EN.get(label, label) if lang == "en" else label,
                    callback_data=token,
                )
            )
        return text[:3900], InlineKeyboardMarkup(
            inline_keyboard=[
                keyboard[i : i + width] for i in range(0, len(keyboard), width)
            ]
        )

    def ask(self, action, label, *args):
        result = self.page(label, [("Annulla", "home")])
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
        pending = self.pending if text is not None else None
        self.clear()
        self.busy = True
        try:
            return await self.run(*route)
        except Exception:  # noqa: BLE001 - never disclose provider exceptions or samples
            if self.db._conn.in_transaction:
                self.db._conn.rollback()
            if pending:
                return self.ask(
                    pending[0],
                    "Operazione rifiutata. Verifica formato, intervallo e identità. Riprova senza dati riservati.",
                    *pending[1:],
                )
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
        if action in (
            "system",
            "backup",
            "updates",
            "notifications",
        ) and self.parent != ("settings",):
            self.parent = ("home",)
        if action in PANELS or action == "home":
            self.lib = None
            self.draft = self.original = None
            self.flow = None
        panel = await self.panels(action, *args)
        if panel:
            return panel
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
        if action == "threshold":
            if not 1 <= int(args[1]) <= 1000000:
                raise ValueError
            return self.confirm(
                f"{args[0]} · {int(args[1])} MB?",
                "cmd",
                f"/settings {args[0]} {int(args[1])}",
            )
        if action == "language":
            return self.page(
                "Lingua pulsanti · " + self.db.get_setting("menu_language", "it"),
                [
                    ("Italiano", "confirm", "Italiano?", "lang", "it"),
                    ("English", "confirm", "English?", "lang", "en"),
                ],
            )
        if action == "lang":
            self.db.set_setting("menu_language", args[0])
            return self.dashboard()
        if action == "roundtrip":
            await asyncio.to_thread(verify_roundtrip, self.db.path)
            return self.page(
                "Backup e ripristino di prova riusciti. Copia temporanea eliminata.", []
            )
        if action == "notifications":
            if args:
                r.prefs.set_enabled(*args)
            return self.page(
                f"Notifiche globali · differite {len(getattr(r.notify, 'pending', {}))} · attesa {max(0, int(getattr(r.notify, 'until', 0) - time.time() + 0.999))} s",
                [("Test locale", "notice"), ("Diagnostica", "system")]
                + [
                    (
                        ("✓ " if r.prefs.enabled(k) else "– ") + k,
                        "confirm",
                        f"Invertire preferenza {k}?",
                        "notifications",
                        k,
                        not r.prefs.enabled(k),
                    )
                    for k in EVENTS
                ],
            )
        if action == "notice":
            return self.page(
                "🔔 Test locale · "
                + str(sum(r.prefs.enabled(k) for k in EVENTS))
                + " categorie attive · nessun evento inviato",
                [("Notifiche", "notifications")],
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
            from ..providers.configurable import checked, identity, validate

            validate(self.key, self.username, self.peer, {"markets": "URL"})
            if (
                self.peer in reg.peer_ids | {self.bot_id, 777000, self.owner}
                or self.key in reg.slots
                or r.sources.get(str(self.peer))
            ):
                raise PermissionError
            await checked(
                self.db,
                self.peer,
                lambda: identity(reg.client, self.username, self.peer),
            )
            return self.page(
                "Identità verificata · @" + self.username,
                [("Adapter passivo", "adapter")],
            )
        if action == "adapter":
            return self.mapping()
        if action == "label":
            self.capability = args[0]
            return self.ask(
                "evidence",
                "Etichetta principale (URL o importo USD). Righe successive facoltative: portfolio total_volume=Volume o total_pnl=Profitto, balance fees=Costi o pnl=Profitto, markets urls=Altro.",
            )
        if action == "evidence":
            version = await install(
                reg,
                self.bot_id,
                self.key,
                self.username,
                self.peer,
                self.capability,
                args[0],
                preview=True,
            )
            return self.confirm(
                f"Test passivo riuscito · v{version} · {args[0]}\nRiverificare @{self.username} ({self.peer}) per {self.capability} e salvare disabilitato?",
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
                (
                    "Riconnessione " + auto,
                    "confirm",
                    "Invertire riconnessione automatica?",
                    "auto",
                    key,
                    "off" if auto == "on" else "on",
                ),
                ("Diagnostica", "cmd", "/connections"),
                ("Associa fonte", "list", ("provider", key)),
            ]
            if isinstance(adapter, Passive):
                items.append(("Versioni mapping", "proofs", key, 0))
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
            return self.confirm(
                f"{key} · timeout {value} s?", "apply_timeout", key, value
            )
        if action == "apply_timeout":
            key, value = args
            self.db.set_setting("timeout/" + key, str(value))
            reg.slots[key].timeout = value
            return await self.run("provider", key)
        if action == "auto":
            self.db.set_setting("auto_reconnect/" + args[0], args[1])
            return await self.run("provider", args[0])
        if action in ("read", "capabilities", "catalog"):
            if action != "catalog" and reg.selected != args[0]:
                raise PermissionError
            if action == "read":
                return self.page(await reg.consult(self.owner, args[1]), [])
            if action == "capabilities":
                return self.page(self.cmd("/capabilities"), [])
            key, n = args
            items = [("◀️ Precedente", "catalog", key, n - 1)] if n > 1 else []
            if catalog_page(self.db, reg.scope(key), n + 1) != "Nessuna osservazione":
                items.append(("Successiva ▶️", "catalog", key, n + 1))
            return self.page(catalog_page(self.db, reg.scope(key), n), items)
        return await self.sources(action, *args)

    def mapping(self):
        return self.page(
            "Scegli una lettura passiva", [(k, "label", k) for k in SHAPES]
        )
