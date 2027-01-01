"""Passive, versioned keyboard observations. No Telegram client or click path."""

from datetime import datetime

from ..security.inline import Category, describe, input_prompt, plain
from ..security.observations import observation_key, tag


class Catalog:
    def __init__(self, db, scope, manifest, rules):
        self.db = db
        self.scope = scope
        self.manifest = manifest
        self.rules = rules
        self._key = observation_key(db.path.parent, (*scope, manifest.mapping))

    def _target(self, data):
        return tag(self._key, b"target", data)

    def menu(self, screen):
        row = self.db.execute(
            "SELECT menu FROM screens WHERE shape='keyboard' AND id=? AND provider=? AND account=? AND mapping=?",
            (screen, *self.scope, self.manifest.mapping),
        ).fetchone()
        return row[0] if row else "unclassified"

    def observe(self, message, *, keyboards=None, parent=None):
        self.event = None
        if (
            type(message.id) is not int
            or message.id <= 0
            or type(message.sender_id) is not int
            or type(message.chat_id) is not int
            or message.sender_id != self.manifest.telegram_id
            or message.chat_id != message.sender_id
            or message.out
            or getattr(message, "fwd_from", None) is not None
            or getattr(message, "via_bot_id", None) is not None
        ):
            return None
        if keyboards is None:
            keyboards = [getattr(message, "buttons", None) or []]
        params = (*self.scope, message.id)
        controls = {}
        labels = []
        for k, keyboard in enumerate(keyboards):
            for r, row in enumerate(keyboard):
                for c, button in enumerate(row):
                    label, kind, fp, category = describe(
                        button, self.rules, fingerprint=self._target
                    )
                    if label:
                        labels.append(plain(label))
                    pos = (k, r, c)
                    # Unknown labels participate in change detection only.
                    identity = button.text if category != Category.DENY else None
                    uid = tag(
                        self._key,
                        b"control",
                        (*params, *pos, identity, kind, fp, category),
                    )
                    controls[pos] = (uid, label, kind, fp, category)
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
        shape = "keyboard" if controls else "text"
        if any(item[2] == "input" for item in controls.values()) or input_prompt(
            message
        ):
            shape = "input"
        parent = parent or getattr(message, "reply_to_msg_id", None)
        if (
            type(parent) is not int
            or not 0 < parent < message.id
            or getattr(getattr(message, "reply_to", None), "reply_to_peer_id", None)
        ):
            parent = None
        stamp = getattr(message, "edit_date", None)
        edited = (
            int(stamp.timestamp() * 1000000)
            if isinstance(stamp, datetime) and stamp.tzinfo
            else None
        )
        layout = tag(
            self._key,
            b"layout",
            (self.manifest.mapping, menu, shape, list(controls.items())),
        )
        with self.db._conn:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute(
                """SELECT id,revision,layout,edited,parent_message FROM screens
                WHERE provider=? AND account=? AND message_id=? ORDER BY revision DESC LIMIT 1""",
                params,
            ).fetchone()
            if old and old["edited"] and (edited is None or edited < old["edited"]):
                return None
            if old and old["layout"] == layout:
                self.db.execute(
                    """UPDATE screens SET observed=CURRENT_TIMESTAMP,
                    parent_message=coalesce(parent_message,?),edited=? WHERE id=?""",
                    (parent, edited, old["id"]),
                )
                return old["id"]
            previous = {}
            if old:
                parent = parent or old["parent_message"]
                for row in self.db.execute(
                    """SELECT keyboard,row_no,col_no,uid,label,kind,fingerprint,classification
                        FROM controls WHERE screen=? AND change_kind!='removed'""",
                    (old["id"],),
                ):
                    previous[row[:3]] = row[3:]
            rev = old["revision"] + 1 if old else 1
            screen = self.db.execute(
                """INSERT INTO screens(provider,account,message_id,mapping,menu,shape,parent_message,edited,revision,layout)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    *params,
                    self.manifest.mapping,
                    menu,
                    shape,
                    parent,
                    edited,
                    rev,
                    layout,
                ),
            ).lastrowid
            for pos in sorted(controls.keys() | previous.keys()):
                if pos not in controls:
                    change = "removed"
                elif pos not in previous:
                    change = "added"
                else:
                    change = (
                        "unchanged" if controls[pos] == previous[pos] else "modified"
                    )
                values = controls.get(pos) or previous[pos]
                self.db.execute(
                    """INSERT INTO controls(screen,keyboard,row_no,col_no,uid,label,kind,fingerprint,classification,change_kind)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (screen, *pos, *values, change),
                )
            if menu == "ambiguous":
                self.event = "menu_ambiguous"
            elif old and (
                controls.keys() != previous.keys()
                or any(v != previous[pos] for pos, v in controls.items())
            ):
                self.event = "keyboard_changed"
            return screen

    def associate(self, screen, button, response):
        if not screen or not response or screen >= response:
            return False
        label, kind, fp, category = describe(
            button, self.rules, fingerprint=self._target
        )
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
                AND s.shape='keyboard' AND s.menu NOT IN ('ambiguous','unclassified') AND t.menu!='ambiguous'
                AND (t.parent_message=s.message_id OR (t.message_id=s.message_id AND t.revision=s.revision+1))
                AND c.change_kind!='removed'
                AND (SELECT count(*) FROM controls d WHERE d.screen=s.id AND d.fingerprint=c.fingerprint AND d.change_kind!='removed')=1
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
    if type(number) is not int or not 1 <= number <= 100000:
        raise ValueError
    rows = db.execute(
        """SELECT s.*, c.keyboard,c.row_no,c.col_no,c.uid,c.label,c.kind,c.classification,c.change_kind,c.response_screen,
        NOT EXISTS (SELECT 1 FROM screens n WHERE n.provider=s.provider AND n.account=s.account
          AND n.message_id=s.message_id AND n.revision>s.revision) current
        FROM screens s LEFT JOIN controls c ON c.screen=s.id
        WHERE s.provider=? AND s.account=? ORDER BY s.id DESC,c.keyboard,c.row_no,c.col_no LIMIT 12 OFFSET ?""",
        (*scope, 12 * (number - 1)),
    )
    lines = [f"{scope[0]} · /inline {number}"]
    for row in rows:
        mode = "osservato" if row["current"] else "storico"
        if row["change_kind"] == "removed":
            mode = "rimosso"
        elif row["kind"] == "InlineButtonTypeDisabled":
            mode = "disattivato"
        parent = f" ← #{row['parent_message']}" if row["parent_message"] else ""
        line = f"{row['menu'][:40]} #{row['message_id']}{parent} v{row['revision']} {mode} · {row['shape']}"
        if row["kind"]:
            line += f" {row['keyboard']}.{row['row_no']}.{row['col_no']} {row['kind']} {row['label'] or '—'} {row['classification']} {row['change_kind']} {row['uid'][:10]}"
        lines.append(line)
    return "\n".join(lines) if len(lines) > 1 else "Nessuna osservazione"
