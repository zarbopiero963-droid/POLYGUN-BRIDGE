import asyncio
import logging
import os
import re
import sqlite3
import time
from pathlib import Path

from telethon import events

from .core.logging_setup import configure_logging
from .core.service import BridgeService
from .database.store import Database
from .management_bot.aiogram_bind import build_dispatcher
from .management_bot.commands import ManagementRouter
from .monitoring.host import snapshot
from .notifications.delivery import Delivery
from .providers import configured
from .queue.intake import Intake
from .security.access import assert_owner
from .signals.contract import policy
from .telegram.receiver import build_telethon_client
from .telegram.wiring import assert_session_private, network_allowed


def boot(db, owner):
    assert_owner(owner, owner)
    with db._conn:
        db.execute(
            "INSERT OR IGNORE INTO settings(key,value) VALUES('telegram_owner',?)",
            (str(owner),),
        )
        if db.get_setting("telegram_owner") != str(owner):
            raise PermissionError
        db.execute("UPDATE consultations SET state='suspended' WHERE state='pending'")
    db.execute(
        "UPDATE requests SET state='suspended' WHERE state IN ('uncertain','in_progress')"
    )
    db.commit()
    return ManagementRouter(BridgeService(db, owner))


def positive_id(key):
    value = os.environ.get(key, "")
    if not value.isascii() or not value.isdigit() or len(value) > 19 or int(value) <= 0:
        raise ValueError(key)
    return int(value)


def client_from_env():
    env = os.environ
    path = Path(env["TELEGRAM_SESSION_PATH"])
    if (
        not path.is_absolute()
        or path.suffix != ".session"
        or path.resolve() != path
        or path.parent.stat().st_mode & 0o077
    ):
        raise PermissionError
    assert_session_private(str(path))
    return build_telethon_client(
        positive_id("TELEGRAM_API_ID"), env["TELEGRAM_API_HASH"], str(path)
    )


PREFIX = Path("/opt/polygun-bridge")


async def readiness(db, connected):
    gate = PREFIX / "maintenance"
    if not gate.exists():
        return
    invocation = os.getenv("INVOCATION_ID", "")
    if not re.fullmatch("[0-9a-f]{32}", invocation):
        raise RuntimeError("maintenance")
    ready = db.path.parent / ("ready-" + invocation)
    ready.touch(mode=0o600, exist_ok=False)
    try:
        async with asyncio.timeout(100):
            while gate.exists():
                if not connected():
                    raise ConnectionError
                await asyncio.sleep(0.2)
    finally:
        ready.unlink(missing_ok=True)


async def monitor(router, notify):
    previous = []
    connected = True
    counter = 0
    while True:
        router.registry.retry_due()
        delivered = await notify.flush()
        online = router.connected()
        if online != connected:
            await notify("telegram_reconnect" if online else "telegram_disconnect")
            connected = online
        if counter % 12 == 0 or delivered == "update_available":
            try:
                sha = (PREFIX / "candidate.sha").read_text().strip()
            except OSError:
                sha = ""
            if (
                re.fullmatch("[0-9a-f]{40}", sha)
                and router.db.get_setting("notified_update") != sha
                and (
                    delivered == "update_available" or await notify("update_available")
                )
            ):
                router.db.set_setting("notified_update", sha)
            alarms = snapshot().alarms(**router.thresholds())
            if alarms and alarms != previous:
                await notify("vps_resources")
            previous = alarms
        counter += 1
        await asyncio.sleep(5)


async def run(router):
    owner = router.service.owner_id
    client = client_from_env()
    registry = bot = notify = None
    try:
        registry = configured(client, router.service, os.environ)
        router.registry = registry
        if os.getenv("MANAGEMENT_BOT_TOKEN"):
            bot, dp = build_dispatcher(
                router, os.environ["MANAGEMENT_BOT_TOKEN"], registry
            )
            if bot.id in registry.peer_ids | {owner, 777000}:
                raise PermissionError
            notify = registry.notify = router.notify = Delivery(
                bot, owner, router.prefs
            )
        async with asyncio.timeout(45):
            await client.connect()
            if not await client.is_user_authorized():
                raise PermissionError
            me = await client.get_me()
            assert_owner(me.id, owner)
            if getattr(me, "bot", False):
                raise PermissionError
        if registry.slots:
            await registry.start()
        if not bot:
            raise PermissionError
        async with asyncio.timeout(15):
            await bot.get_me()
        if not router.db.integrity_ok():
            raise sqlite3.DatabaseError
        peers = registry.peer_ids
        router.connected = client.is_connected
        intake = Intake(router.db, router.sources)
        await readiness(router.db, client.is_connected)

        async def observe(message):
            change = registry.observe(message)
            if change:
                await notify(change)

        @client.on(events.NewMessage())
        async def receive(event):
            try:
                await process(event)
            except sqlite3.Error:
                router.db._conn.rollback()
                await notify("database_error")
                configure_logging().error("intake_failure")

        @client.on(events.MessageEdited())
        async def edited(event):
            try:
                if event.chat_id in peers:
                    await observe(event.message)
                elif (
                    type(event.chat_id) is int
                    and type(event.id) is int
                    and event.id > 0
                ):
                    chat = str(event.chat_id)
                    intake.edited(chat, event.id)
                    if (
                        router.sources.is_authorized(chat)
                        and policy(router.db, router.sources.get(chat)["id"]).notify
                    ):
                        await notify("market_unknown")
            except sqlite3.Error:
                await notify("database_error")

        async def process(event):
            if (
                type(event.chat_id) is not int
                or type(event.id) is not int
                or event.id <= 0
            ):
                return
            if event.chat_id in peers:
                await observe(event.message)
                return
            chat = str(event.chat_id)
            if (
                getattr(event, "sender_id", None) in peers | {bot.id, 777000}
                or event.chat_id in peers | {bot.id, 777000}
                or (event.out and event.chat_id != owner)
                or not router.sources.is_authorized(chat)
            ):
                return
            state = router.service.status()
            if state["paused"] or state["emergency_stop"] or not state["running"]:
                return
            forwarded = getattr(getattr(event, "fwd_from", None), "date", None)
            if getattr(event, "edit_date", None) or (
                forwarded and forwarded > event.date
            ):
                intake.edited(chat, event.id)
                if policy(router.db, router.sources.get(chat)["id"]).notify:
                    await notify("market_unknown")
                return
            result = intake.accept(
                source_telegram_id=chat,
                telegram_message_id=event.id,
                body=event.raw_text or "",
                received_at=min(event.date, forwarded) if forwarded else event.date,
            )
            if not policy(router.db, router.sources.get(chat)["id"]).notify:
                return
            await notify("message_received")
            await notify(
                {
                    "queued": "message_parsed",
                    "duplicate": "duplicate",
                    "suspended": "market_unknown",
                }.get(result["state"], "message_rejected")
            )

        if router.db.get_setting("booted"):
            await notify("restart")
        else:
            router.db.set_setting("booted", "1")
        await notify("service_start")
        watchdog = asyncio.create_task(monitor(router, notify))
        poll = asyncio.create_task(dp.start_polling(bot, close_bot_session=False))
        try:
            await asyncio.wait(
                [poll, watchdog, client.disconnected],
                return_when=asyncio.FIRST_COMPLETED,
            )
            if watchdog.done():
                await watchdog
            if not poll.done():
                await notify("telegram_disconnect")
                raise ConnectionError
            await poll
            return router.restart
        finally:
            registry.cancel()
            watchdog.cancel()
            poll.cancel()
            await asyncio.gather(poll, watchdog, return_exceptions=True)
            await notify("service_stop")
    except (PermissionError, sqlite3.Error) as exc:
        if notify:
            await notify(
                "auth_error" if isinstance(exc, PermissionError) else "database_error"
            )
        raise
    finally:
        router.registry = router.notify = None
        try:
            if registry:
                await registry.shutdown()
        finally:
            try:
                await client.disconnect()
            finally:
                if bot:
                    await bot.session.close()


def main():
    os.umask(0o077)
    logging.getLogger().handlers = [logging.NullHandler()]
    log = configure_logging()
    mode = os.environ.get("POLYGUN_ENABLE_NETWORK", "")
    if not mode:
        log.info("network_disabled")
        return
    if mode not in ("0", "1"):
        raise SystemExit("invalid network mode")
    try:
        owner = positive_id("POLYGUN_OWNER_ID")
    except ValueError:
        raise SystemExit("POLYGUN_OWNER_ID must be a positive integer") from None
    try:
        path = Path(os.environ["POLYGUN_DB"])
        if (
            not path.is_absolute()
            or path.resolve() != path
            or ".session" in path.name.casefold()
        ):
            raise PermissionError
        assert_session_private(str(path))
        db = Database(path)
        try:
            router = boot(db, owner)
            if not network_allowed():
                asyncio.run(readiness(db, lambda: db.integrity_ok()))
                service = router.service
                if not service.status()["emergency_stop"]:
                    service.start(owner)
                while (
                    service.status()["running"]
                    and not service.status()["emergency_stop"]
                ):
                    time.sleep(2)
                return
            restart = asyncio.run(run(router))
        finally:
            db.close()
        if restart:
            raise SystemExit(75)
    except Exception:  # noqa: BLE001 - prevent disclosure of transport and login data
        log.error("runtime_failure")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
