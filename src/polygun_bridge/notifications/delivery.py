"""Coalesce explicitly rate-limited notifications, never replay uncertain sends."""

import asyncio
import json
import logging
import sqlite3
import time

from aiogram.exceptions import ClientDecodeError, TelegramAPIError, TelegramRetryAfter

from .prefs import EVENTS

log = logging.getLogger("polygun_bridge")


class Delivery:
    def __init__(self, bot, owner, prefs):
        self.bot, self.owner, self.prefs = bot, owner, prefs
        self.lock = asyncio.Lock()
        self.key = f"notification_retry/{owner}"
        self.enabled = {k for k in EVENTS if prefs.enabled(k)}
        until, pending = json.loads(prefs.db.get_setting(self.key, "[0,[]]"))
        self.until = max(
            float(until),
            float(prefs.db.get_setting(f"notifications/until/{owner}", "0")),
        )
        self.pending = dict.fromkeys(k for k in pending if k in EVENTS)

    def persist(self):
        self.prefs.db.set_setting(
            self.key, json.dumps([self.until, list(self.pending)])
        )

    async def __call__(self, key):
        if key not in EVENTS:
            return
        async with self.lock:
            try:
                if not (
                    key in self.enabled
                    if key == "database_error"
                    else self.prefs.enabled(key)
                ):
                    return
                if self.pending or time.time() < self.until:
                    if key not in self.pending:
                        self.pending[key] = None
                        self.persist()
                    return
                return await self.send(key)
            except (TelegramAPIError, ClientDecodeError, OSError, sqlite3.Error):
                log.warning("notification_failure")

    async def send(self, key):
        try:
            async with asyncio.timeout(6):
                await self.bot.send_message(self.owner, key, protect_content=True)
            return True
        except TelegramRetryAfter as exc:
            self.until = time.time() + max(1, exc.retry_after)
            self.pending[key] = None
            self.persist()

    async def flush(self):
        async with self.lock:
            if time.time() < self.until or not self.pending:
                return
            try:
                key = next(iter(self.pending))
                enabled = self.prefs.enabled(key)
                # Remove before network I/O. Only an explicit rejection is safe to retry.
                del self.pending[key]
                self.persist()
                if enabled and await self.send(key):
                    return key
            except (TelegramAPIError, ClientDecodeError, OSError, sqlite3.Error):
                log.warning("notification_failure")
