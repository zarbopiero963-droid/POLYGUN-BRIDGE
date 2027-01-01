from datetime import UTC, datetime

from aiogram import Bot, Dispatcher
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from ..polygun.navigation import UnverifiedButton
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
    buttons = [KeyboardButton(text=k) for k in MENU]
    menu = ReplyKeyboardMarkup(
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
        if text.split()[:1] and text.split()[0] in INFO:
            try:
                result = await reader.consult(actor, text)
                event = "polygun_reply"
            except UnverifiedButton:
                result = "Pulsante non verificato. Nessun clic eseguito. Consulta PolyGun direttamente."
            except TimeoutError:
                event = "timeout"
                result = "Tempo scaduto. Verifica la chat PolyGun."
            except Exception:  # noqa: BLE001 - never disclose adapter errors in chat
                result = "Consultazione non confermata. Controlla la chat PolyGun."
        else:
            result = router.handle(actor, text)
            if text in ("/stop", "/emergency"):
                event = "emergency_stop"
            elif text == "/restart":
                event = "restart"
        if event and getattr(router, "notify", None):
            await router.notify(event)
        await message.answer(result[:4000], reply_markup=menu)
        if router.restart:
            await dispatcher.stop_polling()

    return bot, dispatcher
