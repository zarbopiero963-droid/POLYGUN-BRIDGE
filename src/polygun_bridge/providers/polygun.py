"""Only the PolyGun adapter knows this provider's Telegram identity and UI."""

from telethon.errors import FloodWaitError

from ..polygun.fees import MIN_ORDER_USD
from ..polygun.live import Reader
from ..polygun.navigation import OBSERVED, VERIFIED
from ..polygun.navigation import UnverifiedButton as UnknownCallback
from ..polygun.response import extract
from ..polygun.wait import check_wait, defer
from .base import Capability, Evidence, Manifest, Result, State, UnverifiedButton


class Provider:
    config_keys = ("POLYGUN_BOT_USERNAME", "POLYGUN_BOT_ID", "POLYGUN_VISIBLE_READS")

    def __init__(self, client, service, env):
        self.client, self.service = client, service
        self.username = env["POLYGUN_BOT_USERNAME"].removeprefix("@")
        ident = env["POLYGUN_BOT_ID"]
        if (
            not self.username.isascii()
            or not self.username.replace("_", "").isalnum()
            or not ident.isascii()
            or not ident.isdigit()
            or len(ident) > 19
            or int(ident) in (service.owner_id, 777000)
        ):
            raise PermissionError
        peer = int(ident)
        self.visible = env.get("POLYGUN_VISIBLE_READS") == "1"
        capabilities = {}
        for action in ("markets", "balance", "portfolio", "orders"):
            bound = any(key[:2] == (peer, action) for key in VERIFIED)
            capabilities[action] = Capability(
                state=State.PARTIAL
                if self.visible or bound or action == "markets"
                else State.UNKNOWN,
                evidence=(Evidence.DOC, Evidence.TEST),
                requires_argument=action == "markets"
                and not bound
                and not self.visible,
            )
        self.manifest = Manifest(
            id="polygun",
            name="PolyGun",
            minimum=str(MIN_ORDER_USD),
            adapter="2",
            mapping="2-visible" if self.visible else "2",
            telegram_id=peer,
            docs="https://polygun.gitbook.io/polygun-docs/llms.txt",
            capabilities=capabilities,
            menus={"observed": OBSERVED},
            limits=(
                "Consultazione informativa, nessuna estrazione economica verificata",
            ),
        )

    async def connect(self):
        check_wait(self.service.db, self.manifest.telegram_id)
        try:
            peer = await self.client.get_entity("@" + self.username)
        except FloodWaitError as exc:
            defer(self.service.db, self.manifest.telegram_id, exc)
            raise
        if (
            not peer.bot
            or type(peer.id) is not int
            or peer.id != self.manifest.telegram_id
            or not peer.username
            or peer.username.casefold() != self.username.casefold()
        ):
            raise PermissionError
        self.reader = Reader(self.client, peer, self.service, managed=True)

    async def close(self):
        # The runtime, not this adapter, owns the shared Telethon client.
        self.reader = None

    async def read(self, action, argument):
        try:
            visible = self.visible and argument is None
            reply = await self.reader.consult(
                self.service.owner_id,
                "/" + action + (" " + argument if argument else ""),
                visible=visible,
            )
        except UnknownCallback:
            raise UnverifiedButton from None
        try:
            payload = extract(action, reply, argument)
        except ValueError:
            return Result(state="unknown")
        if payload:
            return Result(state="received", payload=payload)
        return Result(state="unknown" if visible else "correlated")
