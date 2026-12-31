"""Passive, versioned keyboard observations. No callback execution here."""

import json
from hashlib import sha256
from ..security.inline import describe, Category


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


class Catalog:
    def __init__(self, db, scope, manifest, rules):
        self.db = db
        self.scope = scope
        self.manifest = manifest
        self.rules = rules

    def observe(self, message, *, keyboards=None, parent=None):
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
        labels = {item[3] for item in rows}
        matches = [
            name
            for name, required in self.manifest.menus.items()
            if required and set(required) <= labels
        ]
        menu = matches[0] if len(matches) == 1 else "unclassified"
        shape = "keyboard" if rows else "text"
        markup = getattr(message, "reply_markup", None)
        if (
            getattr(markup, "placeholder", None)
            or getattr(markup, "force_reply", False)
            or type(markup).__name__ == "ReplyKeyboardForceReply"
        ):
            shape = "input"
        parent = parent or message.reply_to_msg_id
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
                    "UPDATE screens SET observed=CURRENT_TIMESTAMP,parent_message=coalesce(?,parent_message) WHERE id=?",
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
            return screen

    def associate(self, screen, button, response):
        if not screen or not response:
            return
        label, kind, fp, category = describe(button, self.rules)
        with self.db._conn:
            self.db.execute(
                "UPDATE controls SET response_screen=? WHERE screen=? AND label=? AND kind=? AND fingerprint=?",
                (response, screen, label, kind, fp),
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
