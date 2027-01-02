import json
import re
import sqlite3
from dataclasses import asdict
from pathlib import Path

from polygun_bridge.mapping import READ_KINDS
from polygun_bridge.monitoring.host import snapshot
from polygun_bridge.notifications.prefs import EVENTS, NotificationPrefs
from polygun_bridge.providers.history import browse
from polygun_bridge.security.access import assert_owner
from polygun_bridge.sources.registry import SourceRegistry

from ..parsers.messages import unique
from ..signals.contract import Policy, policy
from ..signals.resolution import summary
from ..sources.profiles import profile, save_profile

MENU = {
    "Menu": "/menu",
    "Schermate": "/menus",
    "Catalogo inline": "/inline",
    "Provider": "/providers",
    "Capacità": "/capabilities",
    "Connessioni": "/connections",
    "Backup e ripristino": "/backup",
    "Aggiornamenti": "/updates",
    "Dashboard": "/status",
    "🟢 Avvia servizio": "/resume",
    "🔴 Arresta servizio": "/stop",
    "📡 Fonti Telegram": "/sources",
    "⚙️ Impostazioni": "/settings",
    "⚽ Mercati": "/markets",
    "💰 Saldo": "/balance",
    "📂 Portafoglio": "/portfolio",
    "📋 Ordini": "/orders",
    "📊 Statistiche": "/stats",
    "📜 Storico": "/history",
    "🔔 Notifiche": "/notify",
    "🛡 Sicurezza": "/security",
    "🖥 Stato VPS": "/system",
    "🔄 Riavvia servizio": "/restart",
    "ℹ️ Informazioni": "/version",
}
INFO = frozenset(READ_KINDS)
COMMANDS = tuple(MENU.values()) + (
    "/signal",
    "/signals",
    "/screen",
    "/changes",
    "/start",
    "/help",
    "/logs",
    "/pause",
    "/clear",
    "/emergency",
)


class ManagementRouter:
    def __init__(self, service):
        self.service = service
        self.db = service.db
        self.sources = SourceRegistry(self.db)
        self.prefs = NotificationPrefs(self.db)
        self.notify = None
        self.restart = False
        self.registry = None
        self.connected = lambda: False

    def handle(self, actor, text):
        s = self.service
        assert_owner(actor, s.owner_id)
        parts = MENU.get(text, text).split()
        if not parts:
            return "Usa /help"
        cmd, *args = parts
        try:
            if cmd in ("/start", "/help"):
                return " ".join(
                    cmd
                    for cmd in COMMANDS
                    + (
                        tuple(sorted(self.registry.actions() - set(COMMANDS)))
                        if self.registry
                        else ()
                    )
                    if cmd not in INFO
                    or (self.registry and cmd in self.registry.actions())
                )
            if cmd == "/signal":
                return summary(self, args)
            if cmd == "/signals":
                if not args:
                    return "/signals ID [JSON] · /sources format ID auto|standard|compact|natural|json|text"
                source = self.sources.get(args[0])
                if not source:
                    raise ValueError
                config = policy(self.db, source["id"])
                if len(args) > 1:
                    changes = json.loads(
                        text.split(None, 2)[2], object_pairs_hook=unique
                    )
                    if (
                        not isinstance(changes, dict)
                        or {"account", "provider"} & changes.keys()
                    ):
                        raise ValueError
                    config = Policy.model_validate(
                        config.model_dump(mode="json") | changes
                    )
                    save_profile(
                        self,
                        source,
                        {
                            "format": source["message_format"],
                            "policy": config.model_dump(mode="json"),
                        },
                    )
                return f"{source['message_format']} · {bool(source['enabled'])} · {config.model_dump_json()}"
            if cmd == "/inline":
                if not self.registry:
                    return "Nessun provider"
                if args and (
                    len(args) != 1
                    or not re.fullmatch("[1-9][0-9]{0,4}|100000", args[0])
                ):
                    raise ValueError
                return self.registry.catalog_page(actor, int(args[0]) if args else 1)
            if cmd in ("/menus", "/screen", "/changes", "/capabilities"):
                return (
                    browse(self.registry, cmd, args)
                    if self.registry
                    else "Nessun provider"
                )
            if cmd in ("/providers", "/connections"):
                if not self.registry:
                    return "Nessun provider"
                return self.registry.control(actor, args if cmd == "/providers" else [])
            if cmd == "/backup":
                try:
                    stamp = (
                        Path("/opt/polygun-bridge/backup.status").read_text().strip()
                    )
                except OSError:
                    stamp = ""
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z", stamp):
                    return "Nessun rapporto di backup disponibile."
                return f"Ultimo backup cifrato UTC {stamp}. Ripristino locale a servizio fermo."
            if cmd == "/updates":
                prefix = Path("/opt/polygun-bridge")
                current = (prefix / "current").resolve()
                return f"Release {current.name} · {s.status()['version']} · archivi di rollback {len(list(prefix.glob('release.*.sealed')))}. Aggiornamento locale con SHA revisionato."
            if cmd == "/version":
                return s.status()["version"]
            if cmd == "/system":
                return str(
                    {
                        **asdict(snapshot()),
                        "telegram": self.connected(),
                        "sqlite": self.db.integrity_ok(),
                        **s.status(),
                    }
                )
            if cmd == "/pause":
                s.pause(actor)
                if self.registry:
                    self.registry.cancel()
            elif cmd == "/resume":
                s.resume(actor)
            elif cmd == "/clear":
                s.clear_emergency(actor)
            elif cmd == "/restart":
                self.restart = True
            elif cmd in ("/stop", "/emergency"):
                if self.registry:
                    self.registry.cancel()
                return f"Arresto locale. Pendenti {s.emergency_stop(actor, 'owner_stop')}. Ordini esterni invariati."
            elif cmd == "/security":
                return "Solo proprietario. /stop blocca, /clear sblocca in pausa, /resume riprende."
            elif cmd == "/sources":
                return self.manage(args)
            elif cmd == "/settings":
                if args:
                    key, amount = args
                    if (
                        key not in ("min_ram_mb", "min_disk_mb")
                        or not 1 <= int(amount) <= 1000000
                    ):
                        raise ValueError
                    self.db.set_setting(key, str(int(amount)))
                return "/settings min_ram_mb|min_disk_mb MB\n" + str(self.thresholds())
            elif cmd == "/notify":
                if args:
                    key, value = args
                    self.prefs.set_enabled(key, {"on": True, "off": False}[value])
                return "/notify EVENTO on|off\n" + "\n".join(
                    f"{k} {self.prefs.enabled(k)}" for k in EVENTS
                )
            elif cmd == "/history" and self.registry and self.registry.selected:
                rows = self.db.execute(
                    "SELECT id,action,request_id,state,retry_of FROM consultations WHERE provider=? AND account=? ORDER BY id DESC LIMIT 20",
                    self.registry.scope(self.registry.selected),
                )
                queue = self.db.execute(
                    "SELECT id,state FROM requests r WHERE state='queued' AND NOT EXISTS (SELECT 1 FROM consultations c WHERE c.provider=? AND c.account=? AND c.request_id=r.id) ORDER BY id DESC LIMIT 20",
                    self.registry.scope(self.registry.selected),
                )
                return (
                    "ID, azione, segnale, stato, tentativo precedente. "
                    "Verifica la chat prima di /retry ID per un tentativo sospeso o incerto.\n"
                ) + "\n".join(str(tuple(r)) for r in [*rows, *queue])
            elif cmd in ("/history", "/logs", "/stats"):
                sql = {
                    "/history": "SELECT id,state,created_at FROM requests ORDER BY id DESC LIMIT 20",
                    "/logs": "SELECT created_at,code FROM events ORDER BY id DESC LIMIT 20",
                    "/stats": "SELECT state,count(*) FROM requests GROUP BY state",
                }[cmd]
                return (
                    "\n".join(str(tuple(r)) for r in self.db.execute(sql))
                    or "Nessun dato"
                )
            elif cmd != "/status":
                return "Usa /help"
            return str(s.status())
        except (
            ValueError,
            KeyError,
            RecursionError,
            PermissionError,
            sqlite3.IntegrityError,
        ):
            self.db._conn.rollback()
            return "Operazione rifiutata"

    def thresholds(self):
        return {
            "min_free_disk": int(self.db.get_setting("min_disk_mb", "512")) * 1048576,
            "min_free_ram": int(self.db.get_setting("min_ram_mb", "128")) * 1048576,
        }

    def manage(self, args):
        r = self.sources
        if args:
            op, ident, *rest = args
            ident = str(int(ident))
            if ident == "0":
                raise ValueError
            if op == "add":
                kind, name = rest
                r.add(ident, kind, name)
            elif op == "rename" and rest:
                r.rename(ident, " ".join(rest))
            elif (
                op == "format"
                and len(rest) == 1
                and re.fullmatch(
                    r"auto|standard|compact|natural|text|json(?::[a-zA-Z_]{1,40})?",
                    rest[0],
                )
            ):
                source = r.get(ident)
                if not source:
                    raise ValueError
                save_profile(
                    self, source, profile(self.db, source) | {"format": rest[0]}
                )
            elif op == "remove":
                r.remove(ident)
            else:
                r.set_enabled(ident, {"on": True, "off": False}[op])
        return (
            "/sources add ID tipo nome | on/off/remove ID | rename ID nome | format ID auto/json/text/standard/compact/natural · /signals ID\n"
            + "\n".join(
                f"{x['telegram_id']} {x['name']} {bool(x['enabled'])}"
                for x in r.list_all()
                if not self.db.get_setting(f"removed/{x['id']}")
            )
        )
