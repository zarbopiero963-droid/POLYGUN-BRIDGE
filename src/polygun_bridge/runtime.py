import asyncio
import logging
import os
import sqlite3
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
from .telegram.receiver import build_telethon_client
from .telegram.wiring import assert_session_private, network_allowed


def boot(db, owner):
    if owner <= 0:
        raise ValueError
    bound = db.get_setting("telegram_owner")
    if bound is not None and bound != str(owner):
        raise PermissionError
    if bound is None:
        db.set_setting("telegram_owner", str(owner))
    db.execute(
        "UPDATE requests SET state='suspended' WHERE state IN ('uncertain','in_progress')"
    )
    db.execute("UPDATE consultations SET state='suspended' WHERE state='pending'")
    db.commit()
    return ManagementRouter(BridgeService(db, owner))


def client_from_env():
    env = os.environ
    path = Path(env["TELEGRAM_SESSION_PATH"])
    if (
        not path.is_absolute()
        or path.suffix != ".session"
        or path.is_symlink()
        or path.parent.stat().st_mode & 0o077
    ):
        raise PermissionError
    assert_session_private(str(path))
    return build_telethon_client(
        int(env["TELEGRAM_API_ID"]), env["TELEGRAM_API_HASH"], str(path)
    )


async def run(router):
    client = client_from_env()
    owner = router.service.owner_id
    registry = configured(client, router.service, os.environ)
    router.registry = registry
    bot, dp = build_dispatcher(router, os.environ["MANAGEMENT_BOT_TOKEN"], registry)
    notify = Delivery(bot, owner, router.prefs)
    router.notify = notify
    registry.notify = notify
    try:
        await client.connect()
        if not await client.is_user_authorized() or (await client.get_me()).id != owner:
            await notify("auth_error")
            raise PermissionError
        await bot.get_me()
        if not router.db.integrity_ok():
            raise sqlite3.DatabaseError
        if not registry.slots and registry.unavailable:
            configure_logging().warning("provider_configuration_unavailable")
        peers = {s.adapter.manifest.telegram_id for s in registry.slots.values()}
        router.connected = client.is_connected
        intake = Intake(router.db, router.sources)
        invocation = os.getenv("INVOCATION_ID")
        gate = Path("/opt/polygun-bridge/maintenance")
        if invocation and invocation.isalnum():
            ready = router.db.path.parent / ("ready-" + invocation)
            ready.touch(mode=0o600, exist_ok=False)
            try:
                async with asyncio.timeout(90):
                    while gate.exists():
                        await asyncio.sleep(0.2)
            finally:
                ready.unlink(missing_ok=True)
        elif gate.exists():
            raise RuntimeError("maintenance")

        async def monitor():
            previous = []
            connected = True
            counter = 0
            while True:
                staged = Path("/opt/polygun-bridge/candidate.sha")
                if staged.is_file():
                    sha = staged.read_text().strip()
                    if (
                        len(sha) == 40
                        and all(c in "0123456789abcdef" for c in sha)
                        and router.db.get_setting("notified_update") != sha
                    ):
                        await notify("update_available")
                        router.db.set_setting("notified_update", sha)
                registry.retry_due()
                await notify.flush()
                online = client.is_connected()
                if online != connected:
                    await notify(
                        "telegram_reconnect" if online else "telegram_disconnect"
                    )
                    connected = online
                counter += 1
                if counter % 12:
                    await asyncio.sleep(5)
                    continue
                alarms = snapshot().alarms(**router.thresholds())
                if alarms and alarms != previous:
                    await notify("vps_resources")
                previous = alarms
                await asyncio.sleep(5)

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

        @client.on(events.MessageEdited(incoming=True))
        async def edited(event):
            if event.chat_id in peers:
                try:
                    await observe(event.message)
                except sqlite3.Error:
                    await notify("database_error")

        async def process(event):
            if event.chat_id in peers:
                await observe(event.message)
                return
            chat = str(event.chat_id)
            if (
                event.chat_id in peers | {bot.id, 777000}
                or (event.out and event.chat_id != owner)
                or not router.sources.is_authorized(chat)
            ):
                return
            state = router.service.status()
            if state["paused"] or state["emergency_stop"] or not state["running"]:
                return
            result = intake.accept(
                source_telegram_id=chat,
                telegram_message_id=event.id,
                body=event.raw_text or "",
                received_at=event.date,
            )
            await notify("message_received")
            await notify(
                {
                    "queued": "message_parsed",
                    "duplicate": "duplicate",
                    "suspended": "market_unknown",
                }.get(result["state"], "message_rejected")
            )

        try:
            if router.db.get_setting("booted"):
                await notify("restart")
            else:
                router.db.set_setting("booted", "1")
            await notify("service_start")
            connections = [registry.schedule(k) for k in registry.slots]
            watchdog = asyncio.create_task(monitor())
            poll = asyncio.create_task(dp.start_polling(bot, close_bot_session=False))
            try:
                await asyncio.wait(
                    [poll, watchdog, client.disconnected],
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if not poll.done():
                    await notify("telegram_disconnect")
                    raise ConnectionError
                await poll
                return router.restart
            finally:
                connections.extend(
                    slot.reconnect for slot in registry.slots.values() if slot.reconnect
                )
                for task in connections:
                    task.cancel()
                registry.cancel()
                await asyncio.gather(*connections, return_exceptions=True)
                watchdog.cancel()
                poll.cancel()
                await asyncio.gather(poll, watchdog, return_exceptions=True)
                await notify("service_stop")
        finally:
            router.registry = None
    except sqlite3.Error:
        await notify("database_error")
        raise
    finally:
        try:
            await client.disconnect()
        finally:
            await bot.session.close()


def main():
    os.umask(0o077)
    logging.getLogger().handlers = [logging.NullHandler()]
    log = configure_logging()
    if not network_allowed():
        log.info("network_disabled")
        return
    try:
        db = Database(os.environ["POLYGUN_DB"])
        try:
            restart = asyncio.run(run(boot(db, int(os.environ["POLYGUN_OWNER_ID"]))))
        finally:
            db.close()
        if restart:
            raise SystemExit(75)
    except Exception:  # noqa: BLE001 - suppress sensitive tracebacks at the service boundary
        log.error("runtime_failure")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
