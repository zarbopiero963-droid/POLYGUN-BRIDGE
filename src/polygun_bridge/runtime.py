import asyncio
import logging
import os
from pathlib import Path

from telethon import events

from .core.logging_setup import configure_logging
from .core.service import BridgeService
from .database.store import Database
from .management_bot.aiogram_bind import build_dispatcher
from .management_bot.commands import ManagementRouter
from .providers import configured
from .monitoring.host import snapshot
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
    await client.connect()
    try:
        if not await client.is_user_authorized() or (await client.get_me()).id != owner:
            raise PermissionError
        registry = configured(client, router.service, os.environ)
        router.registry = registry
        peers = {s.adapter.manifest.telegram_id for s in registry.slots.values()}
        bot, dp = build_dispatcher(
            router,
            os.environ["MANAGEMENT_BOT_TOKEN"],
            registry,
        )
        router.connected = client.is_connected
        intake = Intake(router.db, router.sources)

        async def notify(key):
            if router.prefs.enabled(key):
                try:
                    await bot.send_message(owner, key)
                except Exception:
                    configure_logging().warning("notification_failure")

        async def monitor():
            previous = []
            while True:
                alarms = snapshot().alarms(**router.thresholds())
                if alarms and alarms != previous:
                    await notify("vps_resources")
                previous = alarms
                await asyncio.sleep(60)

        @client.on(events.NewMessage())
        async def receive(event):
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
            await notify("service_start")
            connections = [
                asyncio.create_task(registry.connect(k)) for k in registry.slots
            ]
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
                for task in connections:
                    task.cancel()
                registry.cancel()
                await asyncio.gather(*connections, return_exceptions=True)
                watchdog.cancel()
                poll.cancel()
                await asyncio.gather(poll, watchdog, return_exceptions=True)
                await notify("service_stop")
        finally:
            await bot.session.close()
    finally:
        await client.disconnect()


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
    except Exception:
        log.error("runtime_failure")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
