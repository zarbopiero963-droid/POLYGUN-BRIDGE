"""Owner-only control paths. Telethon traffic is synthetic throughout."""

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import pytest
from telethon.errors import FloodWaitError
from telethon.tl.types import User

from polygun_bridge.cli import main
from polygun_bridge.database.store import Database
from polygun_bridge.management_bot.console import HOME, Console
from polygun_bridge.polygun.navigation import VERIFIED
from polygun_bridge.providers import configured
from polygun_bridge.providers.configurable import install, source_identity
from polygun_bridge.providers.polygun import Provider
from polygun_bridge.queue.intake import Intake
from polygun_bridge.runtime import boot
from polygun_bridge.security.archive import backup, restore
from polygun_bridge.security.inline import _REVIEWED
from polygun_bridge.signals.contract import policy
from polygun_bridge.sources.profiles import versions

URL = "https://polymarket.com/it/sports/demo/match"
ENV = {"POLYGUN_BOT_USERNAME": "firstbot", "POLYGUN_BOT_ID": "7"}


def sample(peer, label="Market", value=URL, **kw):
    data = {
        "id": 10,
        "chat_id": peer,
        "sender_id": peer,
        "raw_text": label + ": " + value,
        "date": datetime.now(UTC),
        "edit_date": None,
        "out": False,
        "buttons": [[NS(text="Withdraw", data=b"opaque")]],
    }
    return NS(**(data | kw))


class Transport:
    def __init__(self):
        self.by_id = {7: "firstbot", 8: "alphabot", 9: "betabot"}
        self.messages = {7: sample(7), 8: sample(8), 9: sample(9, "Link")}
        self.reads = []

    async def get_entity(self, target):
        if type(target) == int:
            return User(id=target, bot=False)
        return next(
            User(id=k, username=v, bot=True)
            for k, v in self.by_id.items()
            if "@" + v == target
        )

    async def get_messages(self, peer, limit):
        self.reads.append(peer.id)
        return [self.messages[peer.id]]


@pytest.fixture
def ui(tmp_path):
    db = Database(tmp_path / "db")
    router = boot(db, 1)
    router.handle(1, "/resume")
    router.registry = configured(Transport(), router.service, ENV)
    yield Console(router, router.registry, 99)
    db.close()


DEFAULTS = ("auto", "auto", "Nessuno", "Nessuno", "Nessuno", "3600", "exact", "Sì")


def button(markup, name):
    return next(
        b.callback_data for row in markup.inline_keyboard for b in row if b.text == name
    )


async def path(ui, *route):
    text, keys = await ui.dispatch(1)
    for step in route:
        if step.startswith("✓ ") and " · " in step:
            step += " · " + (
                policy(
                    ui.db, ui.router.sources.get(step.split(" · ")[1])["id"]
                ).provider
                or "libero"
            )
        if step.startswith(">"):
            text, keys = await ui.dispatch(1, text=step[1:])
        else:
            assert keys and any(
                b.text == step for row in keys.inline_keyboard for b in row
            ), (step, text)
            text, keys = await ui.dispatch(1, token=button(keys, step))
    return text


def test_controls(ui):
    async def exercise():
        with pytest.raises(PermissionError):
            await ui.dispatch(2)
        _, keys = await ui.dispatch(1)
        assert len(HOME) == 14
        token = button(keys, "⏸️ Pausa")
        assert "scaduto" in (await ui.dispatch(1, token="ui:unknown"))[0]
        assert ui.router.service.status()["running"]
        ui.until = 0
        assert "scaduto" in (await ui.dispatch(1, token=token))[0]
        await path(ui, "⏸️ Pausa")
        assert ui.router.service.status()["paused"]
        await path(ui, "🔄 Riprendi")
        assert not ui.router.service.status()["paused"]
        await path(ui, "🛑 Stop", "Annulla")
        assert ui.router.service.status()["running"]
        await path(ui, "🛑 Stop", "Conferma")
        assert not ui.router.service.status()["running"]
        await path(ui, "▶️ Avvia")
        assert ui.router.service.status()["running"]
        await path(ui, "🚨 Stop emergenza")
        await path(ui, "🔄 Riprendi")
        assert ui.router.service.status()["emergency_stop"]
        await path(ui, "⚙️ Settings", "🛡️ Sicurezza", "Sblocca", "Conferma")
        assert ui.router.service.status()["paused"]
        assert not ui.router.service.status()["emergency_stop"]

    asyncio.run(exercise())


def test_editor(ui):
    async def exercise():
        r = ui.router
        await path(
            ui,
            "📡 Fonti Telegram",
            "➕ Crea nuova fonte",
            ">Feed",
            ">42",
            *DEFAULTS,
            "Conferma",
            "Test identità",
            "Fonte",
            "Rinomina",
            ">Demo",
            "Abilita",
        )
        assert r.sources.is_authorized("42")
        root = ("📡 Fonti Telegram", "🧩 Configura parser", "✓ Demo · 42")
        body = "#go URL: " + URL + "\nPick: Sopra 2.5\nEsito: YES\nSport: tennis"
        result = await path(
            ui,
            *root,
            "Formato",
            "standard",
            "Lingua",
            "it",
            "Filtro sport",
            ">tennis",
            "Prefisso",
            ">#go",
            "Avvisi",
            "False",
            "Importo USD",
            ">5",
            "Ordine",
            "limit",
            "Prezzo massimo",
            ">0.6",
            "Conflitti",
            "reject",
            "Validità (s)",
            ">60",
            "Duplicati",
            "semantic",
            "Alias selezione",
            ">sopra",
            "over",
            "Associa campo",
            ">pick",
            "selection",
            "Provider/account",
            "polygun",
            "Prova esempio",
            ">" + body,
        )
        assert "Estratti" in result and "Normalizzati" in result and "over" in result
        assert not ui.db.execute("SELECT * FROM messages").fetchall()

        def click(action):
            return ui.dispatch(
                1, token=next(k for k, v in ui.buttons.items() if v[0] == action)
            )

        await click("confirm")
        await click("save")
        row = r.sources.get("42")
        p = policy(ui.db, row["id"])
        assert not p.notify and p.provider == "polygun" and p.account == "1"
        assert p.ttl == 60
        intake = Intake(ui.db, r.sources)

        def accept(mid, text):
            return intake.accept(
                source_telegram_id="42", telegram_message_id=mid, body=text
            )

        assert accept(1, body)["reason"] == "unverified_market"
        assert accept(2, body.replace("tennis", "football"))["reason"] == "filtered"
        assert accept(3, body[4:])["reason"] == "filtered"
        assert accept(4, body.replace("2.5", "2.50"))["state"] == "duplicate"
        assert "invalid_signal" in await path(
            ui, *root, "Prova esempio", ">" + body + "\nOutcome: NO"
        )
        assert "rifiutata" in await path(
            ui, *root, "Prova esempio", ">Export Private Key"
        )
        assert "rifiutata" in await path(ui, *root, "Associa campo", ">eval()")
        history = versions(ui.db, row)
        assert len(history) == 2
        await path(ui, *root, "Versioni", f"v{history[-1][0]}", "Salva", "Conferma")
        assert policy(ui.db, row["id"]).provider is None
        assert r.sources.get("42")["message_format"] == "auto"
        assert len(versions(ui.db, row)) == 3
        await path(
            ui,
            "📡 Fonti Telegram",
            "📋 Elenco fonti",
            "✓ Demo · 42",
            "Disabilita",
            "Elimina",
            "Conferma",
        )
        assert not r.sources.is_authorized("42")
        assert r.handle(1, "/sources on 42") == "Operazione rifiutata"
        assert ui.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 3

    asyncio.run(exercise())


def test_settings(ui):
    async def exercise():
        assert "sqlite" in await path(ui, "📊 Stato sistema")
        assert "Ripristino" in await path(ui, "💾 Backup")
        assert "Rollback" in await path(ui, "⚙️ Settings", "📦 Aggiornamenti")
        await path(ui, "🔔 Notifiche", "✓ message_received", "Conferma")
        assert not ui.router.prefs.enabled("message_received")
        await path(
            ui, "⚙️ Settings", "⏱️ Timeout", "polygun", "Timeout", ">12", "Conferma"
        )
        assert ui.reg.slots["polygun"].timeout == 12
        await path(
            ui,
            "⚙️ Settings",
            "🔄 Riconnessione",
            "polygun",
            "Riconnessione on",
            "Conferma",
        )
        assert ui.db.get_setting("auto_reconnect/polygun") == "off"
        await path(ui, "⚙️ Settings", "🌐 Lingua", "English", "Conferma", "Pause")
        assert ui.router.service.status()["paused"]

    asyncio.run(exercise())


async def create(ui, key, peer, label):
    result = await path(
        ui,
        "🔌 Provider",
        "➕ Aggiungi provider",
        ">" + key,
        ">" + key + "bot",
        ">" + str(peer),
        "Adapter passivo",
        "markets",
        ">" + label,
        "Conferma",
    )
    assert "passive-1" in result
    assert ui.reg.paused(key)
    await path(
        ui, "🔌 Provider", "📋 Elenco provider", key, "Abilita", "Conferma", "Seleziona"
    )
    assert ui.reg.selected == key and ui.reg.slots[key].connected


def test_two_profiles_and_polygun(ui, tmp_path):
    async def exercise():
        reg = ui.reg
        assert isinstance(reg.slots["polygun"].adapter, Provider)
        await reg.connect("polygun")
        assert reg.slots["polygun"].connected
        for key, peer, label in [("alpha", 8, "Market"), ("beta", 9, "Link")]:
            await create(ui, key, peer, label)
            assert reg.client.reads.count(peer) == 2  # preview and fresh verification
            chat = str(100 + peer)
            await path(
                ui,
                "📡 Fonti Telegram",
                "➕ Crea nuova fonte",
                ">Demo",
                ">" + chat,
                *DEFAULTS,
                "Conferma",
                "Abilita",
                "Editor parser",
                "Provider/account",
                key,
                "Salva",
                "Conferma",
            )
            result = Intake(ui.db, ui.router.sources).accept(
                body=URL + " Over 2.5 YES",
                source_telegram_id=chat,
                telegram_message_id=2,
            )
            assert result["fields"]["binding"] == [key, "1"]
            ident = result["request_id"]
            with pytest.raises(PermissionError):
                await reg.consult(1, f"/markets {ident}")
            assert not ui.db.execute(
                "SELECT * FROM consultations WHERE provider=?", (key,)
            ).fetchall()
            assert "market_list" in await path(
                ui,
                "📋 Cronologia",
                "Segnali",
                f"{ident} · unverified_market",
                "Consulta link",
                "Conferma",
            )
            assert reg.client.reads.count(peer) == 3  # one confirmed consultation
            assert "unverified_market" in ui.router.handle(1, f"/signal {ident}")
            assert "permanent" in await path(
                ui, "🔌 Provider", "📋 Elenco provider", key, "Catalogo"
            )
            assert "PARZIALMENTE" in await path(
                ui, "🔌 Provider", "📋 Elenco provider", key, "Capacità"
            )
        assert (
            len(ui.db.execute("SELECT distinct provider FROM snapshots").fetchall())
            == 2
        )
        with pytest.raises(PermissionError):
            await reg.consult(1, "/markets 1", confirmed_signal=True)
        assert "diverso" in ui.router.handle(1, "/signal 1")
        assert not _REVIEWED and not VERIFIED
        reg.client.messages[8] = sample(8, "Available", "3.25 USD", id=11)
        await path(
            ui,
            "🔌 Provider",
            "📋 Elenco provider",
            "alpha",
            "Disabilita",
            "Conferma",
            "Nuova versione mapping",
            "balance",
            ">Available",
            "Conferma",
        )
        assert reg.slots["alpha"].adapter.manifest.mapping == "passive-2"
        await path(
            ui,
            "🔌 Provider",
            "📋 Elenco provider",
            "alpha",
            "Abilita",
            "Conferma",
            "Seleziona",
        )
        assert "3.25" in await path(
            ui, "🔌 Provider", "📋 Elenco provider", "alpha", "Test /balance"
        )
        await reg.shutdown()
        key = tmp_path / "key"
        main(["keygen", str(key)])
        backup(ui.db.path, tmp_path / "copy", key)
        restore(tmp_path / "copy", tmp_path / "restored", key)
        for file in (ui.db.path, tmp_path / "restored"):
            db = Database(file)
            try:
                r = boot(db, 1)
                new = configured(reg.client, r.service, ENV)
                assert set(new.slots) == {"alpha", "beta", "polygun"}
                assert new.slots["alpha"].adapter.manifest.mapping == "passive-2"
                assert policy(db, r.sources.get("108")["id"]).provider == "alpha"
                if file != ui.db.path:
                    assert new.paused("alpha") and r.service.status()["paused"]
                assert db.integrity_ok()
            finally:
                db.close()

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "change",
    [
        {"sender_id": 3},
        {"chat_id": 2},
        {"out": True},
        {"date": datetime.now(UTC) - timedelta(seconds=80)},
        {"raw_text": "Market: " + URL + "\nMarket: " + URL},
        {"raw_text": "Withdraw: " + URL},
        {"via_bot_id": 2},
        {"fwd_from": True},
        {"raw_text": "Market: https://example.com"},
    ],
)
def test_untrusted(ui, change):
    ui.reg.client.messages[8] = sample(8, **change)
    with pytest.raises(ValueError):
        asyncio.run(install(ui.reg, 99, "alpha", "alphabot", 8, "markets", "Market"))
    assert "alpha" not in ui.reg.slots


@pytest.mark.parametrize(
    "key,username,peer,action,label",
    [
        ("polycopy", "alphabot", 8, "markets", "Market"),
        ("alpha", "polycopybot", 8, "markets", "Market"),
        ("alpha", "alphabot", 8, "withdraw", "Market"),
        ("alpha", "alphabot", 8, "markets", "Private Key"),
        ("alpha", "alphabot", 8, "orders", "Market"),
        ("alpha", "alphabot", 9, "markets", "Market"),
        ("alpha", "alphabot", 99, "markets", "Market"),
    ],
)
def test_denied(ui, key, username, peer, action, label):
    with pytest.raises((ValueError, PermissionError)):
        asyncio.run(install(ui.reg, 99, key, username, peer, action, label))
    assert set(ui.reg.slots) == {"polygun"}


def test_flood(ui):
    async def exercise():
        await create(ui, "alpha", 8, "Market")
        ui.reg.client.get_messages = AsyncMock(
            side_effect=FloodWaitError(None, capture=60)
        )
        with pytest.raises(FloodWaitError):
            await ui.reg.consult(1, "/markets")
        await ui.reg.set_enabled(1, "alpha", True)
        assert not ui.reg.slots["alpha"].connected
        new = configured(ui.reg.client, ui.router.service, ENV)
        await new.connect("alpha", manual=True)
        assert not new.slots["alpha"].connected
        ui.reg.client.get_messages.assert_awaited_once()
        with pytest.raises(PermissionError):
            await source_identity(ui.reg, 8, 99)

    asyncio.run(exercise())


def test_columns_and_roundtrip(ui):
    async def exercise():
        ui.router.sources.add("42", "private_chat", "Custom")
        sample_text = URL + " | over 2.5 | NO"
        result = await path(
            ui,
            "📡 Fonti Telegram",
            "🧩 Configura parser",
            "✓ Custom · 42",
            "Crea da esempio",
            "|",
            ">" + sample_text,
            "url",
            "selection",
            "outcome",
            ">" + sample_text,
        )
        assert "Normalizzati" in result and "NO" in result
        await ui.dispatch(
            1, token=next(k for k, v in ui.buttons.items() if v[0] == "confirm")
        )
        await ui.dispatch(
            1, token=next(k for k, v in ui.buttons.items() if v[0] == "save")
        )
        intake = Intake(ui.db, ui.router.sources)
        for i, body in enumerate((sample_text, sample_text + " | YES"), 1):
            result = intake.accept(
                source_telegram_id="42", telegram_message_id=i, body=body
            )
            assert result["reason"] == (
                "unverified_market" if i == 1 else "invalid_signal"
            )
        assert "riusciti" in await path(ui, "💾 Backup", "Prova ripristino", "Conferma")
        assert ui.router.service.status()["running"]

    asyncio.run(exercise())


def test_panel_delivery(ui, monkeypatch):
    _dispatch_check(ui, monkeypatch, True)


def test_telegram_dispatch(ui, monkeypatch):
    _dispatch_check(ui, monkeypatch, False)


def _dispatch_check(ui, monkeypatch, fallback):
    from aiogram.types import CallbackQuery, Chat, Message, Update
    from aiogram.types import User as Actor

    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher

    async def exercise():
        bot, dp = build_dispatcher(ui.router, "99:offline", ui.reg)
        answer = AsyncMock()
        monkeypatch.setattr(Message, "answer", answer)
        from aiogram.exceptions import TelegramBadRequest

        edit = AsyncMock(
            side_effect=TelegramBadRequest(method=None, message="cannot edit")
            if fallback
            else None
        )
        monkeypatch.setattr(Message, "edit_text", edit)
        monkeypatch.setattr(CallbackQuery, "answer", AsyncMock())
        owner = Actor(id=1, is_bot=False, first_name="test")
        msg = Message(
            message_id=8,
            date=datetime.now(UTC),
            chat=Chat(id=1, type="private"),
            from_user=owner,
            text="/menu",
        )
        await dp.feed_update(bot, Update(update_id=1, message=msg))
        keys = answer.await_args.kwargs["reply_markup"]
        assert answer.await_args.kwargs["protect_content"]
        token = button(keys, "⏸️ Pausa")
        assert token.startswith("ui:") and len(token) < 64
        panel = msg.model_copy(
            update={"from_user": Actor(id=99, is_bot=True, first_name="bot")}
        )
        for i, (sender, chat) in enumerate([(2, 1), (1, 3), (1, 1)], 2):
            callback = CallbackQuery(
                id=str(i),
                from_user=owner.model_copy(update={"id": sender}),
                chat_instance="local",
                data=token,
                message=panel.model_copy(
                    update={"chat": Chat(id=chat, type="private")}
                ),
            )
            await dp.feed_update(bot, Update(update_id=i, callback_query=callback))
            assert ui.router.service.status()["paused"] == (i == 4)
        assert edit.await_count == 1 and answer.await_count == 1 + int(fallback)
        ui.router.handle(1, "/resume")
        await dp.feed_update(bot, Update(update_id=5, callback_query=callback))
        assert not ui.router.service.status()["paused"]
        await bot.session.close()

    asyncio.run(exercise())


def test_no_automatic_navigation(ui):
    from polygun_bridge.providers.navigation import ROUTES

    async def exercise():
        assert not ROUTES
        await create(ui, "alpha", 8, "Market")
        message = ui.reg.client.messages[8]
        button = message.buttons[0][0]
        button.click = AsyncMock()
        assert "market_list" in await ui.reg.consult(1, "/markets")
        button.click.assert_not_awaited()
        message.raw_text = "Market: " + URL + "-different"
        assert "non verificata" in await ui.reg.consult(1, "/markets " + URL)
        message.raw_text = "Market: " + URL
        message.date -= timedelta(seconds=80)
        assert "non verificata" in await ui.reg.consult(1, "/markets")

    asyncio.run(exercise())


def test_no_replay_uncertain(ui):
    async def exercise():
        await create(ui, "alpha", 8, "Market")
        ui.router.sources.add("42", "private_chat", "Demo")
        Intake(ui.db, ui.router.sources).accept(
            body=URL + " Over 2.5 YES", source_telegram_id="42", telegram_message_id=1
        )
        ui.reg.client.get_messages = AsyncMock(return_value=[])
        assert "non verificata" in await ui.reg.consult(
            1, "/markets 1", confirmed_signal=True
        )
        ui.reg.retry_due()
        await asyncio.sleep(0)
        import sqlite3

        with pytest.raises(sqlite3.IntegrityError):
            await ui.reg.consult(1, "/markets 1", confirmed_signal=True)
        ui.reg.client.get_messages.assert_awaited_once()
        ui.reg.client.get_messages.return_value = [sample(8)]
        assert "market_list" in await ui.reg.consult(1, "/retry 1")
        assert ui.reg.client.get_messages.await_count == 2

    asyncio.run(exercise())


def test_settings_persist(ui):
    async def exercise():
        await path(
            ui, "⚙️ Settings", "⏱️ Timeout", "polygun", "Timeout", ">9", "Conferma"
        )
        await path(
            ui,
            "⚙️ Settings",
            "🔄 Riconnessione",
            "polygun",
            "Riconnessione on",
            "Conferma",
        )
        again = configured(ui.reg.client, ui.router.service, ENV)
        slot = again.slots["polygun"]
        assert slot.timeout == 9
        slot.retry_at = 1
        again.retry_due()
        assert slot.reconnect is None

    asyncio.run(exercise())


def test_distinct_adapters_end_to_end(ui):
    """Two independent synthetic read contracts and the shipped PolyGun adapter."""
    import json

    from polygun_bridge.providers.base import (
        Capability,
        Evidence,
        Manifest,
        Result,
        State,
    )

    def contract(key):
        return Manifest(
            id=key,
            name=key,
            adapter="test",
            mapping="fixture",
            docs="https://example.org",
            capabilities={
                "markets": Capability(
                    state=State.YES, evidence=(Evidence.TEST,), requires_argument=True
                )
            },
        )

    class StrictMarket:
        manifest = contract("strict")
        verified_signal_markets = frozenset({"total goals"})

        async def connect(self):
            self.active = True

        async def close(self):
            self.active = False

        async def read(self, action, argument):
            assert self.active and action == "markets" and argument == URL
            return Result(
                state="received",
                payload=json.dumps(
                    {
                        "kind": "market",
                        "original_id": "demo",
                        "event_id": "fixture",
                        "market_id": "goals",
                        "status": "open",
                        "market_type": "total goals",
                        "line": "2.5",
                        "updated_at": datetime.now(UTC).isoformat(),
                        "selection": {"label": "over", "outcome": "YES"},
                        "outcomes": ["YES", "NO"],
                        "url": argument,
                    }
                ),
            )

    class CorrelationOnly:
        manifest = contract("echo")

        async def connect(self):
            self.calls = []

        async def close(self):
            self.calls.clear()

        async def read(self, action, argument):
            self.calls.append((action, argument))
            return Result(state="correlated")

    async def simulate():
        reg = ui.reg
        strict = StrictMarket()
        echo = CorrelationOnly()
        reg.register(strict)
        reg.register(echo)
        await reg.start()
        for i, key in enumerate(("strict", "echo"), 1):
            await reg.connect(key)
            chat = str(500 + i)
            ui.router.sources.add(chat, "private_chat", "Feed")
            await path(
                ui,
                "📡 Fonti Telegram",
                "🧩 Configura parser",
                f"✓ Feed · {chat}",
                "Provider/account",
                key,
                "Salva",
                "Conferma",
            )
            await path(ui, "🔌 Provider", "📋 Elenco provider", key, "Seleziona")
            signal = Intake(ui.db, ui.router.sources).accept(
                body=URL + " Over 2.5 YES",
                source_telegram_id=chat,
                telegram_message_id=i,
            )
            assert signal["state"] == "suspended"
            reply = await path(
                ui,
                "📋 Cronologia",
                "Segnali",
                f"{i} · unverified_market",
                "Consulta link",
                "Conferma",
                "Riepilogo",
            )
            assert ("matched" if i == 1 else "unverified_market") in reply
        assert echo.calls == [("markets", URL)]
        assert ui.db.execute("SELECT provider FROM snapshots").fetchone()[0] == "strict"
        assert isinstance(reg.slots["polygun"].adapter, Provider)
        await reg.shutdown()
        assert not strict.active

    asyncio.run(simulate())


@pytest.mark.parametrize("reply_to", [10, 11])
def test_reviewed_navigation_fixture(ui, monkeypatch, reply_to):
    """Explicit synthetic grants for a single binding, never built from a label."""
    from hashlib import sha256
    from types import MappingProxyType
    from unittest.mock import MagicMock

    from polygun_bridge.providers import configurable, navigation
    from polygun_bridge.security import inline

    scope = ("alpha", 8, "passive-1")
    routes = MappingProxyType({(*scope, "markets"): ("landing", "Browse")})
    monkeypatch.setattr(navigation, "ROUTES", routes)
    monkeypatch.setattr(configurable, "ROUTES", routes)

    async def simulate():
        await create(ui, "alpha", 8, "Market")
        btn = NS(text="Browse", data=b"test-only", click=AsyncMock())
        last = sample(8, buttons=[[btn]])
        ui.reg.client.messages[8] = last
        conv = MagicMock()
        ui.reg.client.conversation = MagicMock(return_value=conv)
        conv.__aenter__.return_value.get_response = AsyncMock(
            return_value=sample(8, id=12, reply_to_msg_id=reply_to)
        )
        with pytest.raises(PermissionError):
            await ui.reg.consult(1, "/markets")
        btn.click.assert_not_awaited()
        binding = (*scope, "landing", "markets", "Browse", sha256(btn.data).hexdigest())
        monkeypatch.setattr(inline, "_REVIEWED", frozenset({binding}))
        if reply_to == 10:
            assert "market_list" in await ui.reg.consult(1, "/markets")
        else:
            with pytest.raises(PermissionError):
                await ui.reg.consult(1, "/markets")
        btn.click.assert_awaited_once()

    asyncio.run(simulate())


def test_proof_binding(ui):
    async def simulate():
        await create(ui, "alpha", 8, "Market")
        ui.db.set_setting("proof/1/alpha/1", "{}")
        restored = configured(ui.reg.client, ui.router.service, ENV)
        assert "alpha" not in restored.slots and "alpha" in restored.unavailable
        assert "polygun" in restored.slots

    asyncio.run(simulate())


@pytest.mark.parametrize(
    "capability,label,field",
    [
        ("balance", "Wallet", "balance"),
        ("portfolio", "Holdings", "positions_value"),
        ("orders", "Locked", "locked"),
    ],
)
def test_passive_capabilities(ui, capability, label, field):
    async def simulate():
        ui.reg.client.messages[8] = sample(8, label, "5.25 USD")
        await install(ui.reg, 99, "alpha", "alphabot", 8, capability, label)
        await ui.reg.set_enabled(1, "alpha", True)
        ui.reg.control(1, ["select", "alpha"])
        assert field + ": 5.25" in await ui.reg.consult(1, "/" + capability)
        assert ui.reg.actions() == {"/" + capability}

    asyncio.run(simulate())


def test_legacy_and_editor_restore(ui):
    ui.router.sources.add("42", "private_chat", "Old")
    ui.router.handle(1, '/signals 42 {"ttl":350}')
    ui.router.handle(1, "/sources format 42 standard")
    row = ui.router.sources.get("42")
    assert len(versions(ui.db, row)) == 3
    assert policy(ui.db, row["id"]).ttl == 350


def test_unavailable_source(ui):
    async def simulate():
        ui.reg.client.get_entity = AsyncMock(return_value=User(id=88, bot=False))
        assert "rifiutata" in await path(
            ui, "📡 Fonti Telegram", "➕ Crea nuova fonte", ">Demo", ">42"
        )
        ui.reg.client.get_entity = AsyncMock(
            side_effect=FloodWaitError(None, capture=60)
        )
        assert "rifiutata" in await path(
            ui, "📡 Fonti Telegram", "➕ Crea nuova fonte", ">Demo", ">42"
        )
        assert "rifiutata" in await path(
            ui, "📡 Fonti Telegram", "➕ Crea nuova fonte", ">Demo", ">42"
        )
        ui.reg.client.get_entity.assert_awaited_once()
        assert not ui.router.sources.list_all()

    asyncio.run(simulate())


@pytest.mark.parametrize(
    "broadcast,username,expected",
    [
        (True, "sample", "public_channel"),
        (True, None, "private_channel"),
        (False, "sample", "public_group"),
        (False, None, "private_group"),
    ],
)
def test_channel_identity(ui, broadcast, username, expected):
    from telethon.tl.types import Channel, ChatPhotoEmpty

    entity = Channel(
        id=44,
        title="Demo",
        photo=ChatPhotoEmpty(),
        date=datetime.now(UTC),
        broadcast=broadcast,
        megagroup=not broadcast,
        username=username,
    )
    ui.reg.client.get_entity = AsyncMock(return_value=entity)
    assert asyncio.run(source_identity(ui.reg, -1000000000044, 99)) == expected
    entity.left = True
    with pytest.raises(PermissionError):
        asyncio.run(source_identity(ui.reg, -1000000000044, 99))


EXPECTED = [
    ["▶️ Avvia", "⏸️ Pausa"],
    ["🔄 Riprendi", "🛑 Stop"],
    ["🚨 Stop emergenza", "⚙️ Settings"],
    ["📡 Fonti Telegram", "🧩 Parser"],
    ["🔌 Provider", "📋 Cronologia"],
    ["🔔 Notifiche", "📊 Stato sistema"],
    ["💾 Backup", "🔄 Aggiornamenti"],
]
SECTIONS = {
    "⚙️ Settings": [
        "⏱️ Timeout",
        "🔄 Riconnessione",
        "🔔 Notifiche",
        "🛡️ Sicurezza",
        "💾 Backup e ripristino",
        "🌐 Lingua",
        "🔍 Diagnostica",
        "📦 Aggiornamenti",
        "⬅️ Menu principale",
    ],
    "📡 Fonti Telegram": [
        "➕ Crea nuova fonte",
        "📋 Elenco fonti",
        "✏️ Modifica fonte",
        "🧩 Configura parser",
        "🧪 Test messaggio",
        "⏸️ Sospendi fonte",
        "🗑️ Elimina fonte",
        "⬅️ Menu principale",
    ],
    "🧩 Parser": [
        "➕ Crea parser",
        "📋 Elenco parser",
        "✏️ Modifica regole",
        "📝 Messaggio di esempio",
        "🧩 Associa campi",
        "🧪 Test parser",
        "👁️ Anteprima risultato",
        "💾 Salva versione",
        "🕘 Cronologia versioni",
        "↩️ Ripristina versione",
        "⬅️ Menu principale",
    ],
    "🔌 Provider": [
        "➕ Aggiungi provider",
        "📋 Elenco provider",
        "⚙️ Configura adapter",
        "🧩 Configura mapping",
        "🔘 Catalogo pulsanti",
        "🔗 Associa fonte Telegram",
        "🧪 Test connessione",
        "🟢 Abilita provider",
        "⏸️ Disabilita provider",
        "🔍 Diagnostica",
        "⬅️ Menu principale",
    ],
}


def labels(keys):
    return [[b.text for b in row] for row in keys.inline_keyboard]


@pytest.mark.parametrize("entry", [cell for row in EXPECTED for cell in row])
def test_official_layout(ui, entry):
    async def exercise():
        title, keys = await ui.dispatch(1)
        assert title.startswith("🤖 POLYGUN-BRIDGE") and "attivo" in title
        assert labels(keys) == EXPECTED
        body, sub = await ui.dispatch(1, token=button(keys, entry))
        assert sub and "rifiutata" not in body
        if entry in SECTIONS:
            assert labels(sub) == [[label] for label in SECTIONS[entry]]
            for label in SECTIONS[entry]:
                _, keys = await ui.dispatch(1)
                _, sub = await ui.dispatch(1, token=button(keys, entry))
                text, markup = await ui.dispatch(1, token=button(sub, label))
                assert markup and "rifiutata" not in text, (label, text)
        if entry == "⏸️ Pausa":
            assert "in pausa" in (await ui.dispatch(1))[0]

    asyncio.run(exercise())


def test_shared_library(ui):
    from polygun_bridge.sources.profiles import library

    async def exercise():
        example = URL + " Over 2.5 YES"
        assert "salvata" in await path(
            ui,
            "🧩 Parser",
            "➕ Crea parser",
            ">Sport",
            "compact",
            ">" + example,
            "Salva",
            "Conferma",
        )
        first = ui.revisions()[0][0]
        for chat in ("42", "43"):
            await path(
                ui,
                "📡 Fonti Telegram",
                "➕ Crea nuova fonte",
                ">Desk",
                ">" + chat,
                "Sospendi procedura",
                "Riprendi procedura",
                "it",
                "standard",
                "Nessuno",
                "Sport",
                "Nessuno",
                "3600",
                "exact",
                "Sì",
                "Conferma",
                "Abilita",
            )
            assert ui.router.sources.is_authorized(chat)
        await path(
            ui,
            "🧩 Parser",
            "✏️ Modifica regole",
            "Sport",
            "Prefisso",
            ">#tip",
            "Salva",
            "Conferma",
        )
        assert library(ui.db, "Sport")["policy"]["prefix"] == "#tip"
        intake = Intake(ui.db, ui.router.sources)
        for chat in ("42", "43"):
            local = policy(ui.db, ui.router.sources.get(chat)["id"])
            assert local.template == "Sport" and local.prefix is None
            assert (
                intake.accept(
                    source_telegram_id=chat, telegram_message_id=1, body=example
                )["reason"]
                == "filtered"
            )
            assert (
                intake.accept(
                    source_telegram_id=chat,
                    telegram_message_id=2,
                    body="#tip " + example,
                )["reason"]
                == "unverified_market"
            )
        route = ("🧩 Parser", "↩️ Ripristina versione", "Sport", f"v{first}")
        assert "#tip → None" in await path(ui, *route)
        await path(ui, *route, "Salva", "Conferma")
        assert library(ui.db, "Sport")["policy"]["prefix"] is None
        assert len(ui.revisions()) == 3

    asyncio.run(exercise())


def test_navigation_recovery(ui):
    async def exercise():
        route = ("📡 Fonti Telegram", "➕ Crea nuova fonte", ">Desk", ">42")
        await path(ui, *route, *DEFAULTS, "Annulla")
        assert not ui.router.sources.get("42")
        await path(
            ui, *route, *DEFAULTS[:5], ">999999", ">15", "exact", "No", "Conferma"
        )
        row = ui.router.sources.get("42")
        assert not row["enabled"] and policy(ui.db, row["id"]).ttl == 15
        assert "Fonti Telegram" in await path(
            ui, "📡 Fonti Telegram", "📋 Elenco fonti", "⬅️ Indietro"
        )
        assert "POLYGUN-BRIDGE" in await path(
            ui, "📡 Fonti Telegram", "📋 Elenco fonti", "🏠 Menu principale"
        )
        assert "categorie attive" in await path(ui, "🔔 Notifiche", "Test locale")
        assert "SQLite integro" in await path(
            ui, "🔄 Aggiornamenti", "Rollback", "Conferma"
        )
        assert "attesa obbligatoria" in await path(ui, "📊 Stato sistema", "Aggiorna")

    asyncio.run(exercise())


def test_full_history(ui):
    async def exercise():
        ui.router.sources.add("42", "private_chat", "Sport")
        for i in range(1, 25):
            Intake(ui.db, ui.router.sources).accept(
                source_telegram_id="42",
                telegram_message_id=i,
                body=URL + f" Over {i}.5 YES",
            )
        route = ("📋 Cronologia", "Segnali", "Successiva ▶️", "Successiva ▶️")
        assert "pagina 3" in await path(ui, *route)
        assert "Segnale 1" in await path(ui, *route, "1 · unverified_market")
        assert "pagina 2" in await path(ui, *route, "◀️ Precedente")

    asyncio.run(exercise())


def test_service_snapshot(ui, tmp_path):
    from polygun_bridge.security import snapshots

    async def exercise():
        await path(ui, "💾 Backup", "Crea backup", "Annulla")
        assert not snapshots.listing(ui.db.path)
        await path(
            ui,
            "🧩 Parser",
            "➕ Crea parser",
            ">Demo",
            "compact",
            ">" + URL + " Over 2.5 YES",
            "Salva",
            "Conferma",
        )
        assert "permanente creato" in await path(
            ui, "💾 Backup", "Crea backup", "Conferma"
        )
        (name,) = snapshots.listing(ui.db.path)
        folder, key = snapshots.paths(ui.db.path)
        assert key.stat().st_mode & 0o777 == 0o600 and key.parent != folder
        assert b"library/Demo" not in (folder / name).read_bytes()
        assert "live invariato" in await path(
            ui, "💾 Backup", "Elenco e ripristino", name, "Conferma"
        )
        db = Database(next(folder.glob("restore-*/bridge.db")))
        assert db.get_setting("library/Demo") == ui.db.get_setting("library/Demo")
        assert db.execute("SELECT paused FROM service_state").fetchone()[0]
        db.close()
        assert not ui.router.service.status()["paused"]
        key.chmod(0o644)
        with pytest.raises(PermissionError):
            snapshots.create(ui.db.path)
        key.unlink()
        with pytest.raises(PermissionError):
            snapshots.create(ui.db.path)
        with pytest.raises(ValueError):
            snapshots.stage(ui.db.path, "../db")

    asyncio.run(exercise())


def test_mapping_restore(ui):
    import json

    async def exercise():
        reg = ui.reg
        await install(reg, 99, "alpha", "alphabot", 8, "markets", "Market")
        reg.client.messages[8] = sample(
            8, raw_text="Assets: 20 USD\nTurnover: 30 USD\nNet: -1.50 USD"
        )
        await install(
            reg,
            99,
            "alpha",
            "alphabot",
            8,
            "portfolio",
            "Assets\ntotal_volume=Turnover\ntotal_pnl=Net",
        )
        a = reg.slots["alpha"].adapter
        assert (
            json.loads(a.payload(reg.client.messages[8], "portfolio", None))[
                "total_pnl"
            ]
            == "-1.50"
        )
        route = ("🔌 Provider", "🧩 Configura mapping", "alpha", "v1")
        assert "rifiutata" in await path(ui, *route, "Conferma")
        assert reg.slots["alpha"].adapter is a
        reg.client.messages[8] = sample(8)
        assert "passive-3" in await path(ui, *route, "Conferma")
        recovered = configured(reg.client, ui.router.service, ENV)
        assert recovered.slots["alpha"].adapter.labels == {"markets": "Market"}
        assert recovered.paused("alpha")

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "body",
    [
        "Amount: 2 USD",
        "Amount: 2 USD\nAmount: 2 USD",
        "Amount: 2 USD\nFee: NaN USD",
        "Amount: 2 USD\nFee: 4 USD\nOther: 2 USD",
        "Fee: 4 USD\nAmount: 2 USD",
    ],
)
def test_multiline_closed(ui, body):
    from polygun_bridge.providers.configurable import Passive

    adapter = Passive(
        ui.reg, "alpha", "alphabot", 8, {"balance": "Amount\nfees=Fee"}, 1
    )
    with pytest.raises(ValueError):
        adapter.payload(sample(8, raw_text=body), "balance", None)
    with pytest.raises(ValueError):
        Passive(ui.reg, "alpha", "alphabot", 8, {"balance": "Amount\nfees=amount"}, 1)


def test_provider_probe_and_pause(ui):
    async def exercise():
        await ui.reg.connect("polygun")
        probe = ("🔌 Provider", "🧪 Test connessione", "polygun")
        assert "verificata" in await path(ui, *probe)
        ui.reg.client.by_id[7] = "changed"
        assert "rifiutata" in await path(ui, *probe)
        await path(ui, "🔌 Provider", "⏸️ Disabilita provider", "polygun", "Conferma")
        assert "sospeso" in await path(ui, *probe)

    asyncio.run(exercise())


def test_emergency_while_limited(ui, monkeypatch):
    import time

    from aiogram.types import CallbackQuery, Chat, Message, Update
    from aiogram.types import User as Actor

    from polygun_bridge.management_bot.aiogram_bind import build_dispatcher

    async def exercise():
        bot, dp = build_dispatcher(ui.router, "99:offline", ui.reg)
        delivery = AsyncMock()
        monkeypatch.setattr(Message, "answer", delivery)
        owner = Actor(id=1, is_bot=False, first_name="test")
        msg = Message(
            message_id=7,
            date=datetime.now(UTC),
            chat=Chat(id=1, type="private"),
            from_user=owner,
            text="/menu",
        )
        await dp.feed_update(bot, Update(update_id=1, message=msg))
        data = button(delivery.await_args.kwargs["reply_markup"], "🚨 Stop emergenza")
        ui.db.set_setting("panel_wait/1", str(time.time() + 60))
        query = CallbackQuery(
            id="2",
            from_user=owner,
            chat_instance="local",
            data=data,
            message=msg.model_copy(
                update={"from_user": Actor(id=99, is_bot=True, first_name="bot")}
            ),
        )
        await dp.feed_update(bot, Update(update_id=2, callback_query=query))
        assert ui.router.service.status()["emergency_stop"]
        assert delivery.await_count == 1
        await bot.session.close()

    asyncio.run(exercise())
