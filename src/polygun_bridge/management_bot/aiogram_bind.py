import re
import time
from datetime import UTC, datetime
from hashlib import sha256

from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

from ..providers.base import UnverifiedButton
from ..security.access import AccessDenied, assert_owner
from .commands import COMMANDS, INFO, MENU
from .console import Console


def command_names():
    return tuple(name[1:] for name in COMMANDS)


def private_owner(message, owner):
    sender = message.from_user
    if (
        message.chat.type != "private"
        or sender is None
        or sender.is_bot
        or message.sender_chat is not None
        or message.via_bot is not None
        or message.forward_origin is not None
        or message.sender_business_bot is not None
    ):
        return False
    try:
        assert_owner(message.chat.id, owner)
        assert_owner(sender.id, owner)
    except AccessDenied:
        return False
    return True


def local_pages(reader, number):
    provider = reader.selected
    options = [("Aggiorna", number)]
    if number > 1:
        options.insert(0, ("Indietro", number - 1))
    if (
        number < 100000
        and reader.catalog_page(reader.service.owner_id, number + 1)
        != "Nessuna osservazione"
    ):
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


def scope_id(provider):
    return sha256(provider.encode()).hexdigest()[:12]


def history_links(result):
    header = re.match(
        r"([a-z][a-z0-9_]{0,40}) · /(menus|screen|changes|capabilities) (\d+)(?: (\d+))?",
        result,
    )
    if not header:
        return None
    provider, cmd, first, second = header.groups()
    sid, page = (first, int(second)) if second else ("0", int(first))

    def button(label, command, ident, n=1):
        return InlineKeyboardButton(
            text=label,
            callback_data=f"history:{scope_id(provider)}:{command}:{ident}:{n}",
        )

    links = list(
        dict.fromkeys(re.findall(r"/(screen|changes) ([1-9][0-9]{0,18})\b", result))
    )
    buttons = [
        button(
            ("Schermata " if name == "screen" else "Modifiche ") + ident, name, ident
        )
        for name, ident in links
        if (name, ident) != (cmd, sid)
    ]
    if cmd in ("screen", "changes"):
        buttons.append(button("Schermate", "menus", "0"))
    if page > 1:
        buttons.append(button("Indietro", cmd, sid, page - 1))
    if page < 100000 and result.endswith("\nAltra pagina"):
        buttons.append(button("Avanti", cmd, sid, page + 1))
    if buttons:
        return InlineKeyboardMarkup(
            inline_keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)]
        )
    return None


def build_dispatcher(router, token, reader=None):
    bot = Bot(token=token)
    dispatcher = Dispatcher()
    console = Console(router, reader, bot.id)

    def keyboard():
        available = reader.actions(buttons=True) if reader else set()
        buttons = [
            KeyboardButton(text=k)
            for k, v in MENU.items()
            if v not in INFO or v in available
        ]
        buttons.extend(KeyboardButton(text=cmd) for cmd in sorted(available - INFO))
        return ReplyKeyboardMarkup(
            keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)],
            resize_keyboard=True,
        )

    def local_owner(query):
        owner = router.service.owner_id
        message = query.message
        return not (
            not isinstance(message, Message)
            or message.forward_origin is not None
            or message.sender_chat is not None
            or message.via_bot is not None
            or message.sender_business_bot is not None
            or not message.from_user
            or not message.from_user.is_bot
            or message.from_user.id != bot.id
            or not query.from_user
            or query.from_user.is_bot
            or query.from_user.id != owner
            or message.chat.type != "private"
            or message.chat.id != owner
        )

    @dispatcher.callback_query(F.data.startswith("history:"))
    async def on_history(query):
        if not local_owner(query):
            return
        match = re.fullmatch(
            r"history:([a-f0-9]{12}):(menus|screen|changes|capabilities):([0-9]{1,19}):([1-9][0-9]{0,5})",
            query.data,
        )
        if (
            not reader
            or not reader.selected
            or not match
            or match[1] != scope_id(reader.selected)
        ):
            await query.answer("Riapri /menus")
            return
        _, cmd, sid, page = match.groups()
        if (cmd in ("screen", "changes")) != (sid != "0"):
            await query.answer("Riapri /menus")
            return
        arg = " " + sid if sid != "0" else ""
        result = router.handle(router.service.owner_id, f"/{cmd}{arg} {page}")
        await query.answer()
        await query.message.answer(
            result[:4000], reply_markup=history_links(result), protect_content=True
        )

    @dispatcher.callback_query(F.data.startswith("catalog:"))
    async def on_catalog(query):
        if not local_owner(query):
            return
        owner = router.service.owner_id
        message = query.message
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
        if result == message.text and message.reply_markup == local_pages(
            reader, number
        ):
            return
        try:
            await message.edit_text(result, reply_markup=local_pages(reader, number))
        except TelegramBadRequest:
            await message.answer(
                result, reply_markup=local_pages(reader, number), protect_content=True
            )

    def rate_limited(handler):
        # No replay of a mutation if the edit or acknowledgement was rate limited.
        async def wrapped(event):
            key = f"panel_wait/{router.service.owner_id}"
            if time.time() < float(router.db.get_setting(key, "0")):
                if (
                    isinstance(event, Message)
                    and private_owner(event, router.service.owner_id)
                    and event.text in ("/emergency", "/stop", "/pause")
                ):
                    router.handle(event.from_user.id, event.text)
                elif (
                    not isinstance(event, Message)
                    and local_owner(event)
                    and time.monotonic() <= console.until
                    and console.buttons.get(event.data) == ("emergency",)
                ):
                    console.clear()
                    router.handle(event.from_user.id, "/emergency")
                return
            try:
                return await handler(event)
            except TelegramRetryAfter as exc:
                router.db.set_setting(
                    key,
                    str(
                        max(
                            float(router.db.get_setting(key, "0")),
                            time.time() + max(1, exc.retry_after),
                        )
                    ),
                )

        return wrapped

    @dispatcher.callback_query(F.data.startswith("ui:"))
    @rate_limited
    async def on_panel(query):
        if not local_owner(query):
            return
        if query.data not in console.buttons or time.monotonic() > console.until:
            await query.answer("Pannello scaduto. Riapri /menu.")
            return
        if console.busy:
            await query.answer("Operazione in corso")
            return
        if console.buttons[query.data] == ("emergency",):
            body, markup = await console.dispatch(query.from_user.id, token=query.data)
            await query.answer()
        else:
            await query.answer()
            body, markup = await console.dispatch(query.from_user.id, token=query.data)
        if not markup:
            return
        try:
            await query.message.edit_text(
                body, reply_markup=markup, disable_web_page_preview=True
            )
        except TelegramBadRequest as exc:
            if "message is not modified" not in str(exc).lower():
                await query.message.answer(
                    body,
                    reply_markup=markup,
                    protect_content=True,
                    disable_web_page_preview=True,
                )
        if router.restart:
            await dispatcher.stop_polling()

    @dispatcher.message()
    @rate_limited
    async def on_command(message):
        if not private_owner(message, router.service.owner_id) or not message.text:
            return
        actor = message.from_user.id
        text = MENU.get(message.text, message.text).strip()
        if (
            text not in ("/stop", "/emergency", "/pause")
            and abs((datetime.now(UTC) - message.date).total_seconds()) > 120
        ):
            return
        if text in ("/menu", "/start", "/settings") or (
            console.pending and not text.startswith("/")
        ):
            if text == "/settings" and not console.busy:
                body, markup = await console.run("settings")
            else:
                body, markup = await console.dispatch(
                    actor, text=None if text.startswith("/") else text
                )
            await message.answer(
                body,
                reply_markup=markup,
                protect_content=True,
                disable_web_page_preview=True,
            )
            return
        console.clear()
        parts = text.split()
        if parts[:2] in (["/sources", "add"], ["/sources", "on"]):
            body, markup = console.confirm(
                "Verificare e autorizzare la fonte Telegram?", "verify_command", text
            )
            await message.answer(body, reply_markup=markup, protect_content=True)
            return
        if parts[:1] == ["/restart"] or parts[:2] == ["/sources", "remove"]:
            if parts[0] == "/restart":
                body, markup = console.confirm(
                    "Riavviare il processo gestionale?", "restart"
                )
            else:
                body, markup = console.confirm("Rimuovere la fonte?", "cmd", text)
            await message.answer(body, reply_markup=markup, protect_content=True)
            return
        event = None
        if (
            reader
            and text.strip() == "/markets"
            and "/markets" in reader.actions() - reader.actions(buttons=True)
        ):
            await message.answer(
                "Usa /markets ID oppure /markets URL",
                reply_markup=keyboard(),
                protect_content=True,
            )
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
                reply_markup=local_pages(reader, number),
                protect_content=True,
            )
            return
        if (
            reader
            and len(parts) == 3
            and parts[0] == "/providers"
            and parts[1] in ("on", "off")
        ):
            try:
                result = await reader.manage(actor, parts[1:])
            except (KeyError, ValueError, PermissionError):
                result = "Operazione rifiutata"
        elif parts and (
            parts[0] in INFO | {"/retry"} or (reader and parts[0] in reader.actions())
        ):
            try:
                result = await reader.consult(actor, text)
                event = (
                    "market_unknown"
                    if result.startswith(
                        ("Risposta non verificata", "Risposta correlata")
                    )
                    else "polygun_reply"
                )
            except ConnectionError:
                event = "telegram_disconnect"
                result = "Connessione interrotta. Verifica la chat del provider."
            except UnverifiedButton:
                result = "Pulsante non verificato. Nessun clic eseguito. Consulta il provider direttamente."
            except TimeoutError:
                event = "timeout"
                result = "Tempo scaduto. Verifica la chat del provider."
            except Exception:  # noqa: BLE001 - never disclose adapter errors in chat
                result = "Consultazione non confermata. Controlla la chat del provider."
        else:
            result = router.handle(actor, text)
            if parts[:2] == ["/sources", "add"] and result.startswith("/sources"):
                event = "source_added"
            if text in ("/stop", "/emergency"):
                event = "emergency_stop"
            elif text == "/restart":
                event = "restart"
        if event and getattr(router, "notify", None):
            await router.notify(event)
        if parts and parts[0] in ("/menus", "/screen", "/changes", "/capabilities"):
            markup = history_links(result)
            if markup or parts[0] != "/capabilities":
                await message.answer(
                    result[:4000], reply_markup=markup, protect_content=True
                )
                return
        await message.answer(
            result[:4000], reply_markup=keyboard(), protect_content=True
        )
        if router.restart:
            await dispatcher.stop_polling()

    return bot, dispatcher
