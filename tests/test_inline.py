import asyncio
import time
from hashlib import sha256
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock

import pytest
from telethon import Button
from telethon.tl.custom.messagebutton import MessageButton

from polygun_bridge.database.store import Database
from polygun_bridge.polygun.catalog import RULES
from polygun_bridge.providers import configured
from polygun_bridge.providers.base import Capability, Evidence, Manifest, Result, State
from polygun_bridge.runtime import boot
from polygun_bridge.security import inline


def control(text, data=b"sample", url=None):
    return NS(text=text, data=data, url=url, click=AsyncMock())


def screen(buttons):
    return NS(
        sender_id=7,
        chat_id=7,
        id=11,
        out=False,
        buttons=buttons,
        fwd_from=None,
        via_bot_id=None,
        reply_to_msg_id=None,
        raw_text="ignored",
    )


@pytest.fixture
def reg(tmp_path):
    db = Database(tmp_path / "db")
    service = boot(db, 1).service
    service.resume(1)
    client = MagicMock()
    client.get_entity = AsyncMock(return_value=NS(id=7, username="synthetic", bot=True))
    r = configured(
        client, service, {"POLYGUN_BOT_USERNAME": "synthetic", "POLYGUN_BOT_ID": "7"}
    )
    asyncio.run(r.connect("polygun"))
    yield r
    db.close()


@pytest.mark.parametrize(
    "label",
    [
        "Export Private Key",
        "Export Key",
        "Export Seed Phrase",
        "Reveal Private Key",
        "Withdraw",
        "Withdrawal",
        "Prelievo di fondi",
        "Wιthdraw".replace("ι", "i"),
        "ＷＩＴＨＤＲＡＷ",
        "Retrait",
        "提款",
        "Вывод",
        "سحب",
        "wIth\u200bdraw",
    ],
)
def test_forbidden(label, monkeypatch):
    item = control(label)
    args = ("p", 7, "1", "main", "read")
    monkeypatch.setattr(
        inline, "_REVIEWED", {(*args, label, sha256(item.data).hexdigest())}
    )
    rules = {label: inline.Category.INFO}
    assert inline.describe(item, rules)[3] == inline.Category.DENY
    with pytest.raises(PermissionError):
        asyncio.run(inline.press(*args, item, rules))
    item.click.assert_not_awaited()


@pytest.mark.parametrize(
    "item",
    [
        control("Wallet", b"withdraw"),
        control("Wallet", b"changed"),
        control("Wallet", url="https://example.org/withdraw"),
        control("Buy"),
        control("Settings"),
        control("unknown"),
        control("未知"),
    ],
)
def test_unapproved(item, reviewed_fixture):
    with pytest.raises(PermissionError):
        asyncio.run(
            inline.press("polygun", 7, "3", "dashboard", "balance", item, RULES)
        )
    item.click.assert_not_awaited()


def test_no_production_pins():
    assert not inline.authorized(
        "polygun", 7, "3", "dashboard", "balance", control("Wallet", b"test"), RULES
    )


def test_telethon_types():
    for original, kind in [
        (Button.inline("Next", b"page2"), "callback"),
        (Button.url("Visit", "https://example.org"), "url"),
        (Button.switch_inline("Query", "search"), "input"),
    ]:
        b = MessageButton(None, original, None, None, 1)
        assert inline.describe(b, RULES)[1] == kind


def test_observe(reg):
    item = control("Future")
    msg = screen([[control("Full"), control("Open"), control("Closed")], [item]])
    reg.observe(msg)
    reg.observe(msg)
    assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 1
    assert reg.db.execute("SELECT menu FROM screens").fetchone()[0] == "portfolio"
    assert (
        reg.db.execute(
            "SELECT classification FROM controls WHERE label IS NULL AND classification='unknown'"
        ).fetchone()[0]
        == "unknown"
    )
    item.data = b"changed"
    reg.observe(msg)
    msg.buttons = []
    reg.observe(msg)
    assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 3
    assert "storico" in reg.catalog_page(1)
    item.click.assert_not_awaited()
    with pytest.raises(PermissionError):
        reg.catalog_page(9)


def test_multiple_and_secrets(reg):
    catalog = reg.slots["polygun"].adapter.catalog
    secret = "a" * 64
    marker = "sample-sensitive-target"
    msg = screen([])
    msg.raw_text = secret
    catalog.observe(
        msg,
        keyboards=[
            [[control(secret)]],
            [
                [
                    control("Next", marker.encode()),
                    control("Visit", None, "https://example.org/" + marker),
                ]
            ],
        ],
    )
    assert reg.db.execute("SELECT max(keyboard) FROM controls").fetchone()[0] == 1
    dump = "".join(reg.db._conn.iterdump())
    assert secret not in dump and marker not in dump and "example.org" not in dump
    assert "navigation" in dump


def test_reconnect(reg):
    async def run():
        await reg.manage(1, ["off", "polygun"])
        reg.observe(screen([[control("Next")]]))
        assert not reg.actions()
        assert "connesso" in await reg.manage(1, ["on", "polygun"])
        slot = reg.slots["polygun"]
        slot.connected = False
        slot.retry_at = time.time() - 1
        reg.retry_due()
        await slot.reconnect
        assert slot.connected
        assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 0

    asyncio.run(run())


def test_extra_read_view(reg):
    capability = Capability(state=State.YES, evidence=(Evidence.TEST,))
    m = Manifest(
        id="other",
        name="Other",
        adapter="1",
        mapping="1",
        views={"view_available": "balance"},
        capabilities={"view_available": capability, "withdraw": capability},
    )
    adapter = NS(
        manifest=m,
        connect=AsyncMock(),
        read=AsyncMock(return_value=Result(state="unknown")),
    )
    reg.register(adapter)
    asyncio.run(reg.connect("other"))
    reg.control(1, ["select", "other"])
    assert reg.actions() == {"/view_available"}
    asyncio.run(reg.consult(1, "/view_available"))
    adapter.read.assert_awaited_once_with("view_available", None)


def test_local_pagination(reg, monkeypatch):
    from datetime import UTC, datetime

    from aiogram.types import CallbackQuery, Chat, Message, Update, User

    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher
    from polygun_bridge.management_bot.commands import ManagementRouter

    reg.observe(screen([[control("Next") for _ in range(13)]]))
    router = ManagementRouter(reg.service)
    router.registry = reg
    bot, dp = build_dispatcher(router, "8:offline", reg)
    edit = AsyncMock()
    monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
    monkeypatch.setattr(Message, "edit_text", edit)
    msg = Message(
        message_id=3,
        date=datetime.now(UTC),
        chat=Chat(id=1, type="private"),
        text="page",
        from_user=User(id=8, is_bot=True, first_name="test"),
    )

    async def run():
        for user, data in [
            (2, "catalog:polygun:2"),
            (1, "catalog:other:2"),
            (1, "catalog:polygun:2"),
        ]:
            q = CallbackQuery(
                id="1",
                from_user=User(id=user, is_bot=False, first_name="test"),
                message=msg,
                chat_instance="local",
                data=data,
            )
            await dp.feed_update(bot, Update(update_id=1, callback_query=q))
        await bot.session.close()

    asyncio.run(run())
    edit.assert_awaited_once()
    assert "/inline 2" in edit.await_args.args[0]
    assert reg.db.execute("SELECT COUNT(*) FROM consultations").fetchone()[0] == 0


def test_expired_wait_does_not_retry_unrelated_failures(reg):
    slot = reg.slots["polygun"]
    slot.connected = False
    slot.adapter.connect = AsyncMock(side_effect=ValueError)
    slot.adapter.retry_at = lambda: time.time() - 1
    asyncio.run(reg.connect("polygun"))
    assert slot.retry_at == 0


def test_form_and_isolation(reg):
    msg = screen([])
    msg.reply_markup = NS(force_reply=True)
    reg.observe(msg)
    msg.sender_id = 9
    msg.id = 12
    reg.observe(msg)
    assert reg.db.execute("SELECT COUNT(*) FROM screens").fetchone()[0] == 1
    assert "input" in reg.catalog_page(1)
    with pytest.raises(PermissionError):
        reg.catalog_page(2)


def test_dashboard_and_changes(reg):
    from datetime import UTC, datetime, timedelta

    from polygun_bridge.polygun.navigation import OBSERVED

    buttons = [control("🔍 " + name) for name in OBSERVED]
    msg = screen(
        [
            buttons,
            [
                control("Next"),
                control("Next"),
                control("Mercati"),
                control("未知"),
            ],
        ]
    )
    reg.observe(msg)
    db = reg.db
    assert db.execute("SELECT menu FROM screens").fetchone()[0] == "dashboard"
    assert (
        db.execute("SELECT count(*) FROM controls WHERE label IS NOT NULL").fetchone()[
            0
        ]
        == 19
    )
    assert db.execute("SELECT count(DISTINCT uid) FROM controls").fetchone()[0] == 20
    msg.edit_date = datetime.now(UTC)
    msg.buttons[1] = [
        control("Next", b"modified"),
        control("Next"),
        control("Portafoglio"),
    ]
    msg.buttons.append([control("new")])
    reg.observe(msg)
    msg.edit_date += timedelta(seconds=1)
    reg.observe(msg)
    msg.edit_date -= timedelta(seconds=2)
    msg.buttons = []
    reg.observe(msg)
    assert db.execute("SELECT count(*) FROM screens").fetchone()[0] == 2
    assert dict(
        db.execute(
            "SELECT change_kind,count(*) FROM controls WHERE screen=2 GROUP BY change_kind"
        )
    ) == {"added": 1, "modified": 2, "removed": 1, "unchanged": 17}
    for button in buttons:
        button.click.assert_not_awaited()


@pytest.mark.parametrize(
    "target",
    [
        b"%2577ithdraw",
        b"transfer",
        b"send_funds",
        b"trasferisci",
        b"private_key",
        b"seed-phrase",
        b"123456",
    ],
)
def test_hidden_target(reg, target):
    reg.observe(screen([[control("Wallet", target)]]))
    assert tuple(
        reg.db.execute(
            "SELECT label,fingerprint,classification FROM controls"
        ).fetchone()
    ) == (None, None, "permanent")


@pytest.mark.parametrize(
    "field,value",
    [
        ("out", True),
        ("via_bot_id", 2),
        ("sender_id", True),
        ("fwd_from", NS()),
        ("chat_id", 8),
        ("id", -1),
    ],
)
def test_wrong_origin(reg, field, value):
    msg = screen([[control("Wallet")]])
    setattr(msg, field, value)
    reg.observe(msg)
    assert not reg.db.execute("SELECT 1 FROM screens").fetchone()


def test_catalog_scopes(reg):
    from polygun_bridge.providers.screens import Catalog, page

    db = reg.db
    adapter = reg.slots["polygun"].adapter
    reg.observe(screen([[control("Wallet")]]))
    for scope in (("other", "1"), ("polygun", "2")):
        with db._conn:
            db.execute(
                "INSERT INTO provider_accounts(provider,account) VALUES(?,?)", scope
            )
            db.execute(
                "INSERT INTO mappings(provider,account,version,manifest) VALUES(?,?,'4','{}')",
                scope,
            )
        other = Catalog(
            db, scope, adapter.manifest.model_copy(update={"id": scope[0]}), RULES
        )
        target = other.observe(screen([[control("Next")]]))
        adapter.catalog.associate(1, control("Wallet"), target)
        assert "Wallet" not in page(db, scope, 1)
    assert "Next" not in reg.catalog_page(1)
    assert not db.execute(
        "SELECT 1 FROM controls WHERE response_screen IS NOT NULL"
    ).fetchone()
    assert db.execute("SELECT count(DISTINCT uid) FROM controls").fetchone()[0] == 3


def test_catalog_restore(reg, tmp_path):
    from polygun_bridge.cli import main
    from polygun_bridge.providers.screens import page
    from polygun_bridge.security.archive import backup, restore

    reg.observe(screen([[control("Wallet"), control("short-secret")]]))
    reg.observe(screen([[control("Next")]]))
    key, out, target = [tmp_path / p for p in ("key", "archive", "restored")]
    main(["keygen", str(key)])
    backup(reg.db.path, out, key)
    restore(out, target, key)
    db = Database(target)
    try:
        assert boot(db, 1).service.status()["paused"]
        assert page(db, ("polygun", "1"), 1) == reg.catalog_page(1)
        assert "short-secret" not in "".join(db._conn.iterdump())
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        db.close()


def test_upgrade_v4(tmp_path):
    import sqlite3

    from polygun_bridge.database.store import create_schema_reference

    path = tmp_path / "old"
    conn = sqlite3.connect(path)
    create_schema_reference(conn, 4)
    conn.executescript("""
    INSERT INTO schema_migrations(version) VALUES(1),(2);
    INSERT INTO service_state(id,running,paused,emergency_stop,version) VALUES(1,0,1,0,'old');
    INSERT INTO provider_accounts VALUES('old','1',1);
    INSERT INTO consultations(provider,account,action,state) VALUES('old','1','/balance','unknown');
    """)
    conn.close()
    for _ in range(2):
        db = Database(path)
        assert (
            db.execute("SELECT max(version) FROM schema_migrations").fetchone()[0] == 5
        )
        assert tuple(
            db.execute("SELECT state,retry_of FROM consultations").fetchone()
        ) == ("unknown", None)
        assert db.execute("SELECT paused FROM provider_accounts").fetchone()[0] == 1
        assert not db.execute("SELECT 1 FROM controls").fetchall()
        db.close()


def test_reject_legacy_number_collision(tmp_path):
    import sqlite3

    from polygun_bridge.database.store import create_schema_reference

    path = tmp_path / "legacy"
    conn = sqlite3.connect(path)
    create_schema_reference(conn, 3)
    conn.executescript(
        "INSERT INTO schema_migrations(version) VALUES(4);CREATE TABLE screens(id INTEGER);"
    )
    conn.close()
    with pytest.raises(RuntimeError, match="incompatible"):
        Database(path)
    assert (
        not sqlite3.connect(path)
        .execute("SELECT 1 FROM sqlite_master WHERE name='controls'")
        .fetchone()
    )


def test_changed_menu(reg):
    reg.slots["polygun"].adapter.read = AsyncMock(return_value=Result(state="changed"))
    assert "/inline" in asyncio.run(
        reg.consult(1, "/markets https://polymarket.com/event/test")
    )
    assert (
        reg.db.execute(
            "SELECT detail FROM events WHERE code='menu_unverified'"
        ).fetchone()[0]
        == "polygun"
    )


def test_observation_paused(reg):
    reg.service.pause(1)
    reg.observe(screen([[control("Next")]]))
    assert not reg.db.execute("SELECT 1 FROM screens").fetchone()


@pytest.mark.parametrize(
    "value",
    [
        "OTP 3245",
        "123 456",
        "🔐 １２３４５６",
        "api_hash=short",
        "password:x",
        "token%253Dshort",
        "a" * 32,
        "seed phrase",
        " ".join(["word"] * 12),
        "https://example.org/?code=x",
        "https://user:pass@example.org",
        "pin:92",
        "key=private",
        "01-23-45",
        "login:x",
    ],
)
def test_private_values_leave_no_content_tag(reg, value):
    # Same position and type with different secrets must give the same structure.
    for text, payload in [(value, b"one"), ("OTP", b"two"), ("Wallet", value.encode())]:
        reg.observe(screen([[control(text, payload)]]))
    rows = reg.db.execute(
        "SELECT label,fingerprint,classification FROM controls"
    ).fetchall()
    assert [tuple(row) for row in rows] == [(None, None, "permanent")]
    assert reg.db.execute("SELECT count(*) FROM screens").fetchone()[0] == 1


def test_private_url_and_query(reg):
    query = control("Wallet", None)
    query.inline_query = "token=x"
    reg.observe(
        screen([[query, control("Wallet", None, "https://example.org/?otp=xx")]])
    )
    assert (
        reg.db.execute(
            "SELECT count(*) FROM controls WHERE classification='permanent' AND fingerprint IS NULL"
        ).fetchone()[0]
        == 2
    )


def test_tag_survives_restart(reg, tmp_path):
    from polygun_bridge.providers.screens import Catalog

    item = control("x", b"a")
    msg = screen([[item]])
    reg.observe(msg)
    key = tmp_path / "catalog.key"
    assert key.stat().st_mode & 0o777 == 0o600 and key.stat().st_size == 32
    db = Database(reg.db.path)
    try:
        cat = Catalog(
            db, ("polygun", "1"), reg.slots["polygun"].adapter.manifest, RULES
        )
        assert cat.observe(msg) == 1
        item.text = "y"
        assert cat.observe(msg) == 2
        item.data = b"b"
        assert cat.observe(msg) == 3
        rows = db.execute(
            "SELECT uid,label,fingerprint,change_kind FROM controls ORDER BY screen"
        ).fetchall()
        assert [r[3] for r in rows] == ["added", "modified", "modified"]
        assert rows[0][2] == rows[1][2] != rows[2][2]
        assert all(
            r[1] is None and r[0].startswith("h1:") and r[2].startswith("h1:")
            for r in rows
        )
        assert sha256(b"a").hexdigest() not in "".join(db._conn.iterdump())
    finally:
        db.close()


@pytest.mark.parametrize(
    "fault", ["permissions", "symlink", "hardlink", "short", "directory"]
)
def test_invalid_catalog_key(reg, tmp_path, fault):
    from polygun_bridge.security.observations import observation_key

    key = tmp_path / "catalog.key"
    original = key.read_bytes()
    if fault == "permissions":
        key.chmod(0o644)
    elif fault == "symlink":
        key.symlink_to(key.rename(tmp_path / "other"))
    elif fault == "hardlink":
        (tmp_path / "alias").hardlink_to(key)
    elif fault == "short":
        key.write_bytes(b"x")
    else:
        tmp_path.chmod(0o755)
    with pytest.raises(PermissionError):
        observation_key(tmp_path, ("polygun", "1", "4"))
    assert key.read_bytes() == (b"x" if fault == "short" else original)


def test_scoped_tags_not_authority(reg, monkeypatch):
    from polygun_bridge.providers.screens import Catalog

    item = control("Wallet", b"a")
    adapter = reg.slots["polygun"].adapter
    reg.observe(screen([[item]]))
    tag = reg.db.execute("SELECT fingerprint FROM controls").fetchone()[0]
    assert tag == adapter.catalog._target(item.data)
    for scope in (("other", "1"), ("polygun", "2")):
        assert Catalog(reg.db, scope, adapter.manifest, RULES)._target(item.data) != tag
    args = ("polygun", 7, "4", "dashboard", "balance")
    monkeypatch.setattr(inline, "_REVIEWED", {(*args, "Wallet", tag)})
    assert not inline.authorized(*args, item, RULES)
    assert inline.describe(item, RULES)[2] is None


@pytest.mark.parametrize("same_key", [True, False])
def test_snapshot_separate_key(reg, tmp_path, same_key):
    from polygun_bridge.cli import main
    from polygun_bridge.providers.screens import Catalog
    from polygun_bridge.security.archive import backup, cipher, restore

    msg = screen([[control("x", b"a")]])
    reg.observe(msg)
    key = tmp_path / "archive.key"
    out = tmp_path / "sealed"
    main(["keygen", str(key)])
    backup(reg.db.path, out, key)
    secret = (tmp_path / "catalog.key").read_bytes()
    assert secret not in cipher(key).decrypt(out.read_bytes())
    folder = tmp_path / "recovery"
    folder.mkdir(mode=0o700)
    restore(out, folder / "db", key)
    assert not (folder / "catalog.key").exists()
    if same_key:
        (folder / "catalog.key").touch(mode=0o600)
        (folder / "catalog.key").write_bytes(secret)
    db = Database(folder / "db")
    try:
        cat = Catalog(
            db, ("polygun", "1"), reg.slots["polygun"].adapter.manifest, RULES
        )
        assert cat.observe(msg) == (1 if same_key else 2)
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        db.close()


@pytest.mark.parametrize("route", ["open", "backup", "restore"])
def test_retire_old_catalog(reg, tmp_path, route):
    from polygun_bridge.cli import main
    from polygun_bridge.security.archive import backup, cipher, restore

    reg.observe(screen([[control("Wallet")]]))
    db = reg.db
    old = sha256(b"old").hexdigest()
    with db._conn:
        db.execute("UPDATE screens SET layout=?", (old,))
        db.execute(
            "UPDATE controls SET uid=?,fingerprint=?,label='old label'", (old, old)
        )
    path = db.path
    if route != "open":
        key = tmp_path / "archive.key"
        main(["keygen", str(key)])
        out = tmp_path / "sealed"
        if route == "backup":
            backup(path, out, key)
            assert old.encode() not in cipher(key).decrypt(out.read_bytes())
        else:
            out.touch(mode=0o600)
            out.write_bytes(cipher(key).encrypt(b"PGB1" + db._conn.serialize()))
        path = tmp_path / "new"
        restore(out, path, key)
        assert old.encode() not in path.read_bytes()
    reopened = Database(path)
    try:
        row = reopened.execute(
            "SELECT layout,uid,label,fingerprint FROM screens JOIN controls ON screens.id=controls.screen"
        ).fetchone()
        assert (
            row[0] == "retired"
            and row[1].startswith("retired:")
            and row[2:] == (None, None)
        )
    finally:
        reopened.close()


def test_revision_browser(reg):
    from polygun_bridge.management_bot.commands import ManagementRouter

    router = ManagementRouter(reg.service)
    router.registry = reg
    msg = screen([[control("Next"), control("Mystery")]])
    reg.observe(msg)
    msg.reply_markup = NS(force_reply=True)
    assert reg.observe(msg) is None
    assert "Nessuna variazione" in router.handle(1, "/changes 2")
    msg.buttons = [[control("Next", b"other")], [control("Wallet")]]
    assert reg.observe(msg) == "keyboard_changed"
    assert reg.observe(msg) is None
    report = router.handle(1, "/changes 3")
    for term in ("aggiunto", "rimosso", "destinazione", "/screen 2"):
        assert term in report
    assert "Mystery" not in router.handle(1, "/screen 1")
    assert "/screen 3" in router.handle(1, "Schermate")
    assert "test sintetico" in router.handle(1, "Capacità")
    assert "rifiutata" in router.handle(1, "/screen 999")
    with pytest.raises(PermissionError):
        router.handle(7, "/screen 1")
    reg.selected = "other"
    assert "Wallet" not in router.handle(1, "/screen 3")


def test_ambiguous_menu(reg):
    msg = screen([[control(x) for x in ("Open", "Full", "Closed", "Full")]])
    assert reg.observe(msg) == "menu_ambiguous"
    assert reg.db.execute("SELECT menu FROM screens").fetchone()[0] == "ambiguous"


@pytest.mark.parametrize(
    "reason", ["duplicate", "foreign", "wrong_parent", "ok", "denied"]
)
def test_scoped_association(reg, reason):
    catalog = reg.slots["polygun"].adapter.catalog
    b = control("Withdraw" if reason == "denied" else "Next", b"distinct")
    msg = screen([[control("Full"), control("Open"), control("Closed"), b]])
    if reason == "duplicate":
        msg.buttons[0].append(b)
    origin = catalog.observe(msg)
    reply = screen([])
    reply.id = 12
    reply.reply_to_msg_id = 10 if reason == "wrong_parent" else 11
    target = catalog.observe(reply)
    if reason == "foreign":
        catalog.scope = ("polygun", "2")
    assert catalog.associate(origin, b, target) == (reason == "ok")
    assert not catalog.associate(origin, b, target)
    assert not catalog.associate(origin, b, origin)
    b.click.assert_not_awaited()


def test_retry_cycle(reg, monkeypatch):
    slot = reg.slots["polygun"]
    reg.notify = AsyncMock()
    slot.connected = False
    slot.adapter.connect = AsyncMock(
        side_effect=[ConnectionError, TimeoutError, ConnectionError, None]
    )
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())

    async def run():
        await reg.connect("polygun")
        assert slot.retry_at > time.time()
        reg.retry_due()
        assert slot.reconnect is None
        slot.retry_at = time.time() - 1
        reg.retry_due()
        await slot.reconnect
        assert slot.connected and not slot.retry_at
        assert [x.args[0] for x in reg.notify.await_args_list] == [
            "provider_offline",
            "provider_recovered",
        ]

    asyncio.run(run())


def test_on_during_flood(reg):
    from polygun_bridge.polygun.wait import deadline_key

    slot = reg.slots["polygun"]
    slot.adapter.connect = AsyncMock()
    reg.db.set_setting(deadline_key(7), str(time.time() + 60))

    async def run():
        await reg.manage(1, ["off", "polygun"])
        assert "tentativo" in await reg.manage(1, ["on", "polygun"])
        slot.adapter.connect.assert_not_awaited()
        assert not reg.actions()

    asyncio.run(run())


def test_local_history_callback(reg, monkeypatch):
    from datetime import UTC, datetime

    from aiogram.types import CallbackQuery, Chat, Message, Update, User

    from polygun_bridge.management_bot.aiogram_bind import (
        build_dispatcher,
        history_links,
    )
    from polygun_bridge.management_bot.commands import ManagementRouter

    msg = screen([[control("Next")]])
    reg.observe(msg)
    router = ManagementRouter(reg.service)
    router.registry = reg
    bot, dp = build_dispatcher(router, "8:offline", reg)
    answer = AsyncMock()
    monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
    monkeypatch.setattr(Message, "answer", answer)
    message = Message(
        message_id=3,
        date=datetime.now(UTC),
        chat=Chat(id=1, type="private"),
        text="page",
        from_user=User(id=8, is_bot=True, first_name="test"),
    )
    data = history_links(router.handle(1, "/menus")).inline_keyboard[0][0].callback_data

    async def run():
        for user, payload in [(2, data), (1, "history:withdraw:1"), (1, data)]:
            q = CallbackQuery(
                id="1",
                from_user=User(id=user, is_bot=False, first_name="test"),
                message=message,
                chat_instance="local",
                data=payload,
            )
            await dp.feed_update(bot, Update(update_id=1, callback_query=q))
        await bot.session.close()

    asyncio.run(run())
    answer.assert_awaited_once()
    assert (
        "Next" in answer.await_args.args[0]
        and answer.await_args.kwargs["protect_content"]
    )
    msg.buttons[0][0].click.assert_not_awaited()


def test_history_pages_and_removals(reg):
    from polygun_bridge.management_bot.aiogram_bind import history_links
    from polygun_bridge.management_bot.commands import ManagementRouter

    router = ManagementRouter(reg.service)
    router.registry = reg
    msg = screen([[control("Next", bytes([i])) for i in range(13)]])
    reg.observe(msg)
    msg.buttons = []
    assert reg.observe(msg) == "keyboard_changed"
    msg.buttons = [[control("Next")]]
    reg.observe(msg)
    for i in range(12, 21):
        msg.id = i
        reg.observe(msg)
    for cmd in ("/menus", "/screen 1", "/changes 2"):
        for n, label in ((1, "Avanti"), (2, "Indietro")):
            response = router.handle(1, f"{cmd} {n}")
            markup = history_links(response)
            assert label in [b.text for row in markup.inline_keyboard for b in row]
            assert all(
                len(b.callback_data.encode()) <= 64
                for row in markup.inline_keyboard
                for b in row
            )
    assert router.handle(1, "/changes 2 2").count("rimosso") == 3
    assert "Next" not in router.handle(1, "/screen 2")
    assert "aggiunto" in router.handle(1, "/changes 3")
    assert not reg.db.execute("SELECT 1 FROM consultations").fetchone()


@pytest.mark.parametrize(
    "command",
    [
        "/screen 0",
        "/changes -1",
        "/menus 100001",
        "/screen 9223372036854775808",
        "/changes 1 +2",
        "/capabilities 1_0",
    ],
)
def test_invalid_history_command(reg, command):
    from polygun_bridge.management_bot.commands import ManagementRouter

    router = ManagementRouter(reg.service)
    router.registry = reg
    assert "rifiutata" in router.handle(1, command)


def test_history_scope_and_hidden_text(reg):
    from polygun_bridge.management_bot.commands import ManagementRouter
    from polygun_bridge.providers.screens import Catalog

    router = ManagementRouter(reg.service)
    router.registry = reg
    msg = screen([[control("Over 2.5 YES")]])
    reg.observe(msg)
    msg.buttons = [[control("Over 2.5 NO")]]
    reg.observe(msg)
    assert "identificativo" in router.handle(1, "/changes 2")
    assert "Over" not in router.handle(1, "/screen 2")
    assert not reg.db.execute("SELECT 1 FROM snapshots").fetchone()
    with reg.db._conn:
        reg.db.execute(
            "INSERT INTO provider_accounts(provider,account) VALUES('polygun','99')"
        )
        reg.db.execute(
            "INSERT INTO mappings(provider,account,version,manifest) VALUES('polygun','99','4','{}')"
        )
    other = Catalog(
        reg.db, ("polygun", "99"), reg.slots["polygun"].adapter.manifest, RULES
    )
    assert other.observe(screen([[control("Wallet")]])) == 3
    assert "/screen 3" not in router.handle(1, "/menus")
    for cmd in ("/screen 3", "/changes 3"):
        assert "rifiutata" in router.handle(1, cmd)


def test_history_duplicate_observed_label(reg):
    from polygun_bridge.polygun.navigation import OBSERVED

    msg = screen([[control(x) for x in OBSERVED] + [control("🔍 Markets")]])
    assert reg.observe(msg) == "menu_ambiguous"
    assert reg.observe(msg) is None


def test_prompt_disables_dashboard_binding(reg):
    from polygun_bridge.polygun.navigation import OBSERVED

    cat = reg.slots["polygun"].adapter.catalog
    msg = screen([[control(name, name.encode()) for name in OBSERVED]])
    msg.reply_markup = NS(force_reply=True)
    sid = cat.observe(msg)
    assert cat.menu(sid) == "unclassified"
    assert "input" in reg.catalog_page(1)


def test_parent_and_association_are_distinct(reg):
    from polygun_bridge.management_bot.commands import ManagementRouter

    router = ManagementRouter(reg.service)
    router.registry = reg
    cat = reg.slots["polygun"].adapter.catalog
    button = control("Next", b"distinct")
    origin = cat.observe(
        screen([[control("Full"), control("Open"), control("Closed"), button]])
    )
    reply = screen([])
    reply.id = 12
    reply.reply_to_msg_id = 11
    target = cat.observe(reply)
    assert "Risposta al messaggio di /screen 1" in router.handle(1, "/screen 2")
    assert "→ /screen 2" not in router.handle(1, "/screen 1")
    assert cat.associate(origin, button, target)
    assert "→ /screen 2" in router.handle(1, "/screen 1")
    assert not cat.associate(origin, button, target)
    button.click.assert_not_awaited()
