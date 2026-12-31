import re
from datetime import UTC, datetime

from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from .commands import COMMANDS, INFO, MENU


def command_names():
    return tuple(name[1:] for name in COMMANDS)


def private_owner(message, owner):
    return (
        message.chat.type == "private"
        and message.chat.id == owner
        and message.from_user
        and message.from_user.id == owner
    )


def local_pages(provider, number):
    options = [("Aggiorna", number)]
    if number > 1:
        options.insert(0, ("Indietro", number - 1))
    if number < 100000:
        options.append(("Avanti", number + 1))
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=label, callback_data=f"catalog:{provider}:{n}"
                )
                for label, n in options
            ]
        ]
    )


def history_links(result):
    # Local SQLite ids only. No provider data can become an outbound request.
    links = list(
        dict.fromkeys(re.findall(r"/(screen|changes) ([1-9][0-9]{0,18})\b", result))
    )
    if not links:
        return None
    buttons = [
        InlineKeyboardButton(
            text=("Schermata " if cmd == "screen" else "Modifiche ") + sid,
            callback_data=f"history:{cmd}:{sid}",
        )
        for cmd, sid in links[:12]
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    )


def build_dispatcher(router, token, reader=None):
    bot = Bot(token=token)
    dispatcher = Dispatcher()

    @dispatcher.callback_query(F.data.startswith("history:"))
    async def on_history(query):
        owner = router.service.owner_id
        message = query.message
        if (
            not message
            or not query.from_user
            or query.from_user.id != owner
            or message.chat.type != "private"
            or message.chat.id != owner
        ):
            return
        match = re.fullmatch(r"history:(screen|changes):([1-9][0-9]{0,18})", query.data)
        if not match:
            await query.answer("Riapri /menus")
            return
        result = router.handle(owner, f"/{match[1]} {match[2]}")
        await query.answer()
        await message.answer(
            result[:4000], reply_markup=history_links(result), protect_content=True
        )

    @dispatcher.callback_query(F.data.startswith("catalog:"))
    async def on_catalog(query):
        owner = router.service.owner_id
        message = query.message
        if (
            not message
            or not query.from_user
            or query.from_user.id != owner
            or message.chat.type != "private"
            or message.chat.id != owner
        ):
            return
        match = re.fullmatch(
            r"catalog:([a-z][a-z0-9_]{0,40}):([1-9][0-9]{0,5})", query.data
        )
        if (
            not reader
            or not match
            or reader.selected != match[1]
            or int(match[2]) > 100000
        ):
            await query.answer("Riapri /inline")
            return
        number = int(match[2])
        result = reader.catalog_page(owner, number)
        await query.answer()
        if result == message.text:
            return
        try:
            await message.edit_text(result, reply_markup=local_pages(match[1], number))
        except TelegramBadRequest:
            await message.answer(
                result, reply_markup=local_pages(match[1], number), protect_content=True
            )

    @dispatcher.message()
    async def on_command(message):
        actor = router.service.owner_id
        if not private_owner(message, actor) or not message.text:
            return
        text = MENU.get(message.text, message.text)
        if (
            text not in ("/stop", "/emergency", "/pause")
            and abs((datetime.now(UTC) - message.date).total_seconds()) > 120
        ):
            return
        if message.forward_origin is not None:
            return
        parts = text.split()
        if reader and reader.selected in reader.slots and parts[:1] == ["/inline"]:
            if len(parts) > 2 or (
                len(parts) == 2
                and not re.fullmatch(r"[1-9][0-9]{0,4}|100000", parts[1])
            ):
                await message.answer("Usa /inline oppure /inline NUMERO")
                return
            number = int(parts[1]) if len(parts) > 1 else 1
            await message.answer(
                reader.catalog_page(actor, number),
                reply_markup=local_pages(reader.selected, number),
                protect_content=True,
            )
            return
        if reader and parts[:1] == ["/providers"]:
            try:
                result = await reader.manage(actor, parts[1:])
            except (ValueError, KeyError):
                result = "Provider o azione non valida"
        elif parts and (parts[0] in INFO or (reader and parts[0] in reader.actions())):
            try:
                result = await reader.consult(actor, text)
                if router.notify:
                    await router.notify(
                        "market_unknown"
                        if result.startswith(
                            ("Risposta non verificata", "Provider temporaneamente")
                        )
                        else "polygun_reply"
                    )
            except Exception:  # noqa: BLE001 - never return raw adapter failures to Telegram
                result = "Consultazione non confermata. Controlla la chat originale."
        else:
            result = router.handle(actor, text)
            if router.notify and result.startswith("Arresto locale"):
                await router.notify("emergency_stop")
            if (
                router.notify
                and text.split()[:2] == ["/sources", "add"]
                and result.startswith("/sources")
            ):
                await router.notify("source_added")
        if parts[:1] and parts[0] in ("/menus", "/screen", "/changes"):
            await message.answer(
                result[:4000], reply_markup=history_links(result), protect_content=True
            )
            return
        available = reader.actions() if reader else set()
        buttons = [
            KeyboardButton(text=k)
            for k, v in MENU.items()
            if v not in INFO or v in available
        ]
        buttons.extend(KeyboardButton(text=cmd) for cmd in sorted(available - INFO))
        menu = ReplyKeyboardMarkup(
            keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)],
            resize_keyboard=True,
        )
        await message.answer(result[:4000], reply_markup=menu, protect_content=True)
        if router.restart:
            await dispatcher.stop_polling()

    return bot, dispatcher
