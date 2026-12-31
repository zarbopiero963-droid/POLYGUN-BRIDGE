"""Interactive login under the service account only."""

import asyncio
import getpass
import os

from .runtime import client_from_env


async def login():
    client = client_from_env()
    try:
        await client.start(
            phone=lambda: getpass.getpass("Telefono: "),
            code_callback=lambda: getpass.getpass("OTP: "),
            password=lambda: getpass.getpass("2FA: "),
        )
        if (await client.get_me()).id != int(os.environ["POLYGUN_OWNER_ID"]):
            raise PermissionError
    finally:
        await client.disconnect()


if __name__ == "__main__":
    os.umask(0o077)
    asyncio.run(login())
