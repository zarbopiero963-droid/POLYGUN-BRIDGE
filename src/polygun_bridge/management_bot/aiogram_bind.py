from datetime import datetime, UTC
from aiogram import Bot, Dispatcher
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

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
        if text.split()[:1] and text.split()[0] in INFO:
            try:
                result = await reader.consult(actor, text)
            except Exception:
                result = "Consultazione non confermata. Controlla la chat PolyGun."
        else:
            result = router.handle(actor, text)
        await message.answer(result[:4000], reply_markup=menu)
        if router.restart:
            await dispatcher.stop_polling()

    return bot, dispatcher
