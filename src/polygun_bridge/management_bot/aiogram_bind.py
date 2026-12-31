"""Aiogram 3 binding.

The dispatcher is constructed only when aiogram is installed and a token is
passed by the caller. Tests never pass a token. Command text is delegated to
ManagementRouter, which already enforces the owner allow-list.
"""

from __future__ import annotations

from polygun_bridge.management_bot.commands import COMMANDS, ManagementRouter


def command_names() -> tuple[str, ...]:
    return tuple(name[1:] for name in COMMANDS)


def build_dispatcher(router: ManagementRouter, token: str | None):
    if not token:
        raise RuntimeError("management bot token is required to open Telegram")
    from aiogram import Bot, Dispatcher
    from aiogram.filters import Command
    from aiogram.types import Message

    bot = Bot(token=token)
    dispatcher = Dispatcher()

    @dispatcher.message(Command(*command_names()))
    async def on_command(message: Message) -> None:
        actor = message.from_user.id if message.from_user else None
        text = message.text or ""
        await message.answer(router.handle(actor, text))

    return bot, dispatcher
