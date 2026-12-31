"""Passive, versioned keyboard observations. No callback execution here."""

import json
from hashlib import sha256

from ..security.inline import Category, describe


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def input_prompt(message):
    markup = getattr(message, "reply_markup", None)
    return bool(
        getattr(markup, "placeholder", None)
        or getattr(markup, "force_reply", False)
        or type(markup).__name__ == "ReplyKeyboardForceReply"
    )


class Catalog:
    def __init__(self, db, scope, manifest, rules):
        self.db = db
        self.scope = scope
        self.manifest = manifest
        self.rules = rules

    def observe(self, message, *, keyboards=None, parent=None):
        self.event = None
        if (
            message.sender_id != self.manifest.telegram_id
            or message.chat_id != message.sender_id
            or message.out
            or message.fwd_from
            or message.via_bot_id
        ):
            return None
        if keyboards is None:
            keyboards = [message.buttons or []]
        rows = []
        for k, keyboard in enumerate(keyboards):
            for r, row in enumerate(keyboard):
                for c, button in enumerate(row):
                    rows.append((k, r, c, *describe(button, self.rules)))
        labels = [item[3] for item in rows if item[6] != Category.DENY]
        matches = [
            name
            for name, required in self.manifest.menus.items()
            if required and set(required) <= set(labels)
        ]
        menu = "unclassified"
        if matches:
            menu = (
                matches[0]
                if len(matches) == 1
                and all(labels.count(x) == 1 for x in self.manifest.menus[matches[0]])
                else "ambiguous"
            )
        shape = "keyboard" if rows else "text"
        if input_prompt(message):
            shape = "input"
        parent = parent or message.reply_to_msg_id
        if parent == message.id:
            parent = None
        layout = digest(
            (
                self.manifest.mapping,
                menu,
                shape,
                rows,
                str(getattr(message, "edit_date", None)),
            )
        )
        params = (*self.scope, message.id)
        with self.db._conn:
            old = self.db.execute(
                "SELECT id,revision,layout FROM screens WHERE provider=? AND account=? AND message_id=? ORDER BY revision DESC LIMIT 1",
                params,
            ).fetchone()
            if old and old["layout"] == layout:
                self.db.execute(
                    "UPDATE screens SET observed=CURRENT_TIMESTAMP,parent_message=coalesce(parent_message,?) WHERE id=?",
                    (parent, old["id"]),
                )
                return old["id"]
            rev = old["revision"] + 1 if old else 1
            screen = self.db.execute(
                """INSERT INTO screens(provider,account,message_id,mapping,menu,shape,parent_message,revision,layout)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (*params, self.manifest.mapping, menu, shape, parent, rev, layout),
            ).lastrowid
            for k, r, c, label, kind, fp, category in rows:
                uid = digest((*params, k, r, c, label, kind, fp))
                self.db.execute(
                    "INSERT INTO controls(screen,keyboard,row_no,col_no,uid,label,kind,fingerprint,classification) VALUES(?,?,?,?,?,?,?,?,?)",
                    (screen, k, r, c, uid, label, kind, fp, category),
                )
            if menu == "ambiguous":
                self.event = "menu_ambiguous"
            elif old:
                from .history import changes

                if next(changes(self.db, screen, old["id"]), None):
                    self.event = "keyboard_changed"
            return screen

    def associate(self, screen, button, response):
        if not screen or not response or screen >= response:
            return False
        label, kind, fp, category = describe(button, self.rules)
        if (
            category not in (Category.INFO, Category.NAV)
            or kind != "callback"
            or not fp
        ):
            return False
        with self.db._conn:
            matches = self.db.execute(
                """
                SELECT c.rowid FROM controls c JOIN screens s ON c.screen=s.id
                JOIN screens t ON t.provider=s.provider AND t.account=s.account AND t.mapping=s.mapping
                WHERE s.provider=? AND s.account=? AND s.mapping=? AND s.id=? AND t.id=?
                AND s.menu NOT IN ('ambiguous','unclassified') AND t.menu!='ambiguous'
                AND (t.parent_message=s.message_id OR (t.message_id=s.message_id AND t.revision=s.revision+1))
                AND c.label=? AND c.kind=? AND c.fingerprint=? AND c.classification=?""",
                (
                    *self.scope,
                    self.manifest.mapping,
                    screen,
                    response,
                    label,
                    kind,
                    fp,
                    category,
                ),
            ).fetchall()
            if len(matches) != 1:
                return False
            return (
                self.db.execute(
                    "UPDATE controls SET response_screen=? WHERE rowid=? AND response_screen IS NULL",
                    (response, matches[0][0]),
                ).rowcount
                == 1
            )


def page(db, scope, number):
    if number < 1 or number > 100000:
        raise ValueError
    rows = db.execute(
        """SELECT s.menu,s.message_id,s.revision,s.shape,c.keyboard,c.label,c.kind,c.classification,c.row_no,c.col_no,c.response_screen,
    NOT EXISTS (SELECT 1 FROM screens n WHERE n.provider=s.provider AND n.account=s.account AND n.message_id=s.message_id AND n.revision>s.revision) current
    FROM screens s LEFT JOIN controls c ON c.screen=s.id
    WHERE s.provider=? AND s.account=? ORDER BY s.id DESC,c.keyboard,c.row_no,c.col_no LIMIT 12 OFFSET ?""",
        (*scope, 12 * (number - 1)),
    )
    lines = [f"{scope[0]} · /inline {number}"]
    for row in rows:
        mode = "osservato" if row["current"] else "storico"
        if row["kind"] == "InlineButtonTypeDisabled":
            mode = "disattivato"
        label = (
            row["label"]
            if row["classification"]
            in (Category.INFO, Category.NAV, Category.CONFIG, Category.OWNER)
            else "—"
        )
        position = (
            "—"
            if row["keyboard"] is None
            else f"{row['keyboard']}.{row['row_no']}.{row['col_no']}"
        )
        lines.append(
            f"{position} {row['menu']} #{row['message_id']} v{row['revision']} {mode} · {row['kind'] or row['shape']} {label} {row['classification'] or ''}"
        )
    return "\n".join(lines) if len(lines) > 1 else "Nessuna osservazione"
