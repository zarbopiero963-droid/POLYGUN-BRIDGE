"""Private, explicitly invoked Telethon login. Never log the account or codes."""

import asyncio
import getpass
import logging
import os
import sys

from telethon.errors import SessionPasswordNeededError

from .runtime import client_from_env, positive_id
from .security.access import assert_owner


async def login():
    owner = positive_id("POLYGUN_OWNER_ID")
    client = client_from_env()
    try:
        await client.connect()
        if not await client.is_user_authorized():
            phone = getpass.getpass("Telefono: ")
            code = await client.send_code_request(phone)
            try:
                await client.sign_in(
                    phone=phone,
                    code=getpass.getpass("OTP: "),
                    phone_code_hash=code.phone_code_hash,
                )
            except SessionPasswordNeededError:
                await client.sign_in(password=getpass.getpass("2FA: "))
        account = await client.get_me()
        assert_owner(account.id, owner)
        if account.bot:
            raise PermissionError
    finally:
        await client.disconnect()


if __name__ == "__main__":
    os.umask(0o077)
    logging.getLogger().handlers = [logging.NullHandler()]
    if not sys.stdin.isatty():
        raise SystemExit("Terminale privato richiesto")
    try:
        asyncio.run(login())
    except Exception:  # noqa: BLE001 - prevent disclosure of transport and login data
        raise SystemExit(
            "Accesso non confermato. Verificare identità e sessione."
        ) from None
