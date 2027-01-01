from datetime import UTC, datetime

from aiogram import Bot, Dispatcher
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from ..providers.base import UnverifiedButton
from ..security.access import AccessDenied, assert_owner
from .commands import COMMANDS, INFO, MENU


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


def build_dispatcher(router, token, reader=None):
    bot = Bot(token=token)
    dispatcher = Dispatcher()

    def keyboard():
        available = reader.actions(buttons=True) if reader else set()
        buttons = [
            KeyboardButton(text=k)
            for k, v in MENU.items()
            if v not in INFO or v in available
        ]
        return ReplyKeyboardMarkup(
            keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)],
            resize_keyboard=True,
        )

    @dispatcher.message()
    async def on_command(message):
        if not private_owner(message, router.service.owner_id) or not message.text:
            return
        actor = message.from_user.id
        text = MENU.get(message.text, message.text)
        if (
            text not in ("/stop", "/emergency", "/pause")
            and abs((datetime.now(UTC) - message.date).total_seconds()) > 120
        ):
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
        if (
            reader
            and len(parts) == 3
            and parts[0] == "/providers"
            and parts[1] in ("on", "off")
        ):
            try:
                result = await reader.set_enabled(actor, parts[2], parts[1] == "on")
            except (KeyError, ValueError, PermissionError):
                result = "Operazione rifiutata"
        elif parts and parts[0] in INFO | {"/retry"}:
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
        await message.answer(
            result[:4000], reply_markup=keyboard(), protect_content=True
        )
        if router.restart:
            await dispatcher.stop_polling()

    return bot, dispatcher
