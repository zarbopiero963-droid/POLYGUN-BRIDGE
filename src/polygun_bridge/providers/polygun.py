from telethon.errors import FloodWaitError
from ..polygun.wait import check_wait, defer
from ..polygun.response import extract
from ..polygun.fees import MIN_ORDER_USD
from ..polygun.live import Reader
from ..polygun.catalog import INFO_ACTIONS, MenuMismatch
from .base import Manifest, Capability, State, Evidence, Result


class Provider:
    config_keys = ("POLYGUN_BOT_USERNAME", "POLYGUN_BOT_ID")

    def __init__(self, client, service, env):
        self.client, self.service = client, service
        self.username = env["POLYGUN_BOT_USERNAME"].lstrip("@")
        actions = ("markets", "balance", "portfolio", "orders")
        self.manifest = Manifest(
            id="polygun",
            name="PolyGun",
            minimum=str(MIN_ORDER_USD),
            adapter="2",
            mapping="2",
            telegram_id=int(env["POLYGUN_BOT_ID"]),
            docs="https://polygun.gitbook.io/polygun-docs/llms.txt",
            capabilities={
                k: Capability(
                    state=State.PARTIAL, evidence=(Evidence.DOC, Evidence.TEST)
                )
                for k in actions
            },
            menus={"dashboard": tuple(INFO_ACTIONS[k] for k in actions)},
            limits=("Navigazione informativa, contenuto non verificato",),
        )

    async def connect(self):
        check_wait(self.service.db, self.manifest.telegram_id)
        try:
            peer = await self.client.get_entity(self.username)
        except FloodWaitError as exc:
            defer(self.service.db, self.manifest.telegram_id, exc)
            raise
        if (
            not peer.bot
            or peer.id != self.manifest.telegram_id
            or peer.username.casefold() != self.username.casefold()
        ):
            raise PermissionError
        self.reader = Reader(self.client, peer, self.service)

    async def read(self, action, argument):
        try:
            reply = await self.reader.consult(
                self.service.owner_id,
                "/" + action + (" " + argument if argument else ""),
            )
        except (MenuMismatch, ValueError):
            return Result(state="changed")
        try:
            payload = extract(action, reply, argument)
        except ValueError:
            return Result(state="unknown")
        if payload:
            return Result(state="received", payload=payload)
        return Result(state="unknown")
