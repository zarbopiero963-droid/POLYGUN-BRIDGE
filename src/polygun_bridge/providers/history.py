"""Owner-only, read-only navigation over observed Telegram screens."""

from ..security.inline import Category


def controls(db, screen):
    return {
        (r["keyboard"], r["row_no"], r["col_no"]): r
        for r in db.execute(
            "SELECT * FROM controls WHERE screen=? AND change_kind!='removed' ORDER BY keyboard,row_no,col_no",
            (screen,),
        )
    }


def changes(db, screen, previous):
    before, after = controls(db, previous), controls(db, screen)
    for pos in sorted(before.keys() | after.keys()):
        old, new = before.get(pos), after.get(pos)
        if not old:
            yield pos, "aggiunto"
        elif not new:
            yield pos, "rimosso"
        else:
            fields = [
                label
                for key, label in (
                    ("kind", "tipo"),
                    ("label", "testo"),
                    ("fingerprint", "destinazione"),
                    ("classification", "classe"),
                )
                if old[key] != new[key]
            ]
            if not fields and old["uid"] != new["uid"]:
                fields.append("identificativo")
            if fields:
                yield pos, ", ".join(fields)


def number(value):
    if (
        not value.isascii()
        or not value.isdecimal()
        or value.startswith("0")
        or len(value) > 19
    ):
        raise ValueError
    n = int(value)
    if not 1 <= n < 2**63:
        raise ValueError
    return n


def browse(reg, cmd, args):
    db = reg.db
    key = reg.selected
    if key not in reg.slots:
        return "Nessun provider selezionato"
    scope = reg.scope(key)
    detail = cmd in ("/screen", "/changes")
    if len(args) not in (int(detail), int(detail) + 1):
        return f"Usa {cmd}" + (" ID" if detail else "") + " [pagina]"
    page = number(args[-1]) if len(args) > int(detail) else 1
    if page > 100000:
        raise ValueError
    offset = 10 * (page - 1)
    title = f"{key} · {cmd} " + (f"{args[0]} " if detail else "") + str(page)
    if cmd == "/menus":
        rows = db.execute(
            """SELECT * FROM screens WHERE provider=? AND account=?
            ORDER BY id DESC LIMIT 11 OFFSET ?""",
            (*scope, offset),
        )
        items = [
            f"/screen {r['id']} · {r['menu']} · {r['shape']} · v{r['revision']} · {r['observed']} UTC"
            for r in rows
        ]
    elif cmd == "/capabilities":
        slot = reg.slots[key]
        manifest = slot.adapter.manifest
        title += f" · mapping {manifest.mapping}"
        actions = reg.actions()
        items = []
        for name, c in sorted(manifest.capabilities.items())[offset : offset + 11]:
            sources = ", ".join(c.evidence) or "nessuna evidenza"
            action = f"/{name}" if "/" + name in actions else name
            items.append(
                f"{action} · {c.state} · {sources} · {c.verified_on or 'senza data'}"
            )
    else:
        sid = number(args[0])
        row = db.execute(
            "SELECT * FROM screens WHERE provider=? AND account=? AND id=?",
            (*scope, sid),
        ).fetchone()
        if not row:
            raise ValueError
        title += f" · {row['menu']} · {row['shape']} · mapping {row['mapping']} · v{row['revision']}"
        previous = db.execute(
            "SELECT id FROM screens WHERE provider=? AND account=? AND message_id=? AND revision=?",
            (*scope, row["message_id"], row["revision"] - 1),
        ).fetchone()
        if previous:
            title += f"\nPrecedente /screen {previous[0]} · /changes {sid}"
        if cmd == "/changes":
            if not previous:
                return title + "\nPrima osservazione"
            items = [
                f"{k}.{r}.{c} · {delta}"
                for (k, r, c), delta in changes(db, sid, previous[0])
            ]
            if not items:
                return title + "\nNessuna variazione rilevabile nei pulsanti"
        else:
            parent = db.execute(
                """SELECT id FROM screens WHERE provider=? AND account=? AND message_id=? AND id<? AND mapping=? ORDER BY id DESC LIMIT 1""",
                (*scope, row["parent_message"], sid, row["mapping"]),
            ).fetchone()
            if parent:
                title += f"\nRisposta al messaggio di /screen {parent[0]}"
            items = []
            for (k, r, c), b in controls(db, sid).items():
                label = (
                    "—"
                    if b["classification"] in (Category.DENY, Category.UNKNOWN)
                    else b["label"]
                )
                link = (
                    f" → /screen {b['response_screen']}"
                    if b["response_screen"]
                    and db.execute(
                        "SELECT 1 FROM screens WHERE id=? AND provider=? AND account=? AND mapping=?",
                        (b["response_screen"], *scope, row["mapping"]),
                    ).fetchone()
                    else ""
                )
                items.append(
                    f"{k}.{r}.{c} · {b['kind']} · {label} · {b['classification']}{link}"
                )
        items = items[offset : offset + 11]
    return "\n".join([title, *(items[:10] or ["Nessun elemento"])]) + (
        "\nAltra pagina" if len(items) > 10 else ""
    )
