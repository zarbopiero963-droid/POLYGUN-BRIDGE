from .prefs import EVENTS
import asyncio
import logging
from aiogram.exceptions import TelegramRetryAfter


class Delivery:
    def __init__(self, bot, owner, prefs):
        self.bot, self.owner, self.prefs = bot, owner, prefs
        self.until = 0
        self.enabled = {k for k in EVENTS if prefs.enabled(k)}

    async def __call__(self, key):
        loop = asyncio.get_running_loop()
        if loop.time() < self.until:
            return
        try:
            allowed = (
                key in self.enabled
                if key == "database_error"
                else self.prefs.enabled(key)
            )
            if allowed:
                async with asyncio.timeout(6):
                    await self.bot.send_message(self.owner, key, protect_content=True)
        except TelegramRetryAfter as exc:
            self.until = loop.time() + exc.retry_after
        except Exception:
            logging.getLogger("polygun_bridge").warning("notification_failure")
