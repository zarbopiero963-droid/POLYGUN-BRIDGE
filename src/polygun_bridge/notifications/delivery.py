import asyncio
import logging
import sqlite3
import time

from aiogram.exceptions import TelegramRetryAfter

from .prefs import EVENTS


class Delivery:
    def __init__(self, bot, owner, prefs):
        self.bot, self.owner, self.prefs = bot, owner, prefs
        self.deadline = f"notifications/until/{owner}"
        self.until = float(prefs.db.get_setting(self.deadline, "0"))
        self.enabled = {k for k in EVENTS if prefs.enabled(k)}

    async def __call__(self, key):
        if time.time() < self.until:
            return False
        try:
            allowed = (
                key in self.enabled
                if key == "database_error"
                else self.prefs.enabled(key)
            )
            if allowed:
                async with asyncio.timeout(6):
                    await self.bot.send_message(self.owner, key, protect_content=True)
                return True
        except TelegramRetryAfter as exc:
            self.until = max(self.until, time.time() + exc.retry_after)
            try:
                self.prefs.db.set_setting(self.deadline, str(self.until))
            except sqlite3.Error:
                logging.getLogger("polygun_bridge").warning(
                    "notification_delay_not_saved"
                )
        except Exception:  # noqa: BLE001 - avoid leaking Telegram exception data
            logging.getLogger("polygun_bridge").warning("notification_failure")
        return False
