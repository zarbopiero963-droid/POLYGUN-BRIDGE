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
                if router.notify:
                    await router.notify(
                        "market_unknown"
                        if result.startswith("Risposta non verificata")
                        else "polygun_reply"
                    )
            except Exception:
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
            if (
                reader
                and text.startswith("/providers on ")
                and result.startswith("/providers")
            ):
                await reader.connect(text.split()[-1])
        available = reader.actions() if reader else set()
        buttons = [
            KeyboardButton(text=k)
            for k, v in MENU.items()
            if v not in INFO or v in available
        ]
        menu = ReplyKeyboardMarkup(
            keyboard=[buttons[i : i + 2] for i in range(0, len(buttons), 2)],
            resize_keyboard=True,
        )
        await message.answer(result[:4000], reply_markup=menu, protect_content=True)
        if router.restart:
            await dispatcher.stop_polling()

    return bot, dispatcher
