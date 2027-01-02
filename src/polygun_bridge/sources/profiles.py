"""Atomic parser revisions over the existing SQLite settings audit trail."""

import json
import re

from ..security.inline import prohibited, sensitive
from ..signals.contract import Policy, policy

FORMATS = ("auto", "standard", "compact", "natural", "json", "text")


def safe_name(text):
    if (
        not re.fullmatch(r"[\w][\w .'-]{0,39}", text)
        or sensitive(text)
        or prohibited(text)
        or re.search(r"(?i)otp|password|token|secret|passcode|session|\d{4}", text)
    ):
        raise ValueError
    return text


def profile(db, row):
    return {
        "format": row["message_format"],
        "policy": policy(db, row["id"]).model_dump(mode="json"),
    }


def versions(db, row):
    return db.execute(
        "SELECT id,new_value FROM settings_history WHERE key=? ORDER BY id DESC",
        (f"parser/{row['id']}",),
    ).fetchall()


def save_profile(router, row, draft):
    db = router.db
    config = Policy.model_validate(draft["policy"])
    resolve(db, draft)
    fmt = draft["format"]
    if (
        fmt not in FORMATS
        and not (fmt == "columns" and config.columns)
        and not re.fullmatch("json:[a-zA-Z_]{1,40}", fmt)
    ):
        raise ValueError
    if config.provider and (
        not router.registry
        or config.provider not in router.registry.slots
        or config.account != str(router.service.owner_id)
    ):
        raise ValueError
    ident = row["id"]
    key = f"parser/{ident}"
    with db._conn:
        current = profile(db, row)
        # Keep the pre-editor configuration, including changes by legacy commands.
        if current != draft and json.loads(db.get_setting(key, "null")) != current:
            db.execute(
                "INSERT INTO settings_history(key,new_value) VALUES(?,?)",
                (key, json.dumps(current)),
            )
        db.execute("UPDATE sources SET message_format=? WHERE id=?", (fmt, ident))
        db.execute(
            """INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP""",
            (f"signals/{ident}", config.model_dump_json()),
        )
        db.set_setting(key, json.dumps(draft))


def allowed_scope(db, source_id, fields, scope):
    current = policy(db, source_id)
    return (not current.provider or (current.provider, current.account) == scope) and (
        "binding" not in fields or tuple(fields["binding"]) == scope
    )


SHARED = {"prefix", "sport", "aliases", "fields", "columns", "separator", "language"}


def library(db, name):
    return json.loads(db.get_setting("library/" + safe_name(name), "null"))


def resolve(db, draft):
    data = draft["policy"]
    name = data.get("template")
    if not name:
        return draft["format"], Policy.model_validate(data)
    saved = library(db, name)
    if not saved:
        raise ValueError
    return saved["format"], Policy.model_validate(
        data | {k: saved["policy"][k] for k in SHARED}
    )
