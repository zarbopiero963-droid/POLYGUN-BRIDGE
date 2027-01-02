"""Optional code-reviewed, read-only routes, never populated from Telegram."""

from types import MappingProxyType

from ..core.consultation import guard
from ..models import Freshness
from ..queue.intake import restricted
from ..security.inline import Category, authorized, input_prompt, press
from ..telegram.freshness import classify

# (provider, pinned peer, mapping, action) -> (menu id, trusted label).
# A second exact grant in security.inline is mandatory for each callback.
ROUTES = MappingProxyType({})


async def reviewed_read(adapter, action, last):
    manifest = adapter.manifest
    scope = (manifest.id, manifest.telegram_id, manifest.mapping)
    route = ROUTES.get((*scope, action))
    if route is None:
        return last
    menu, label = route
    if (
        last.out
        or last.sender_id != scope[1]
        or last.chat_id != scope[1]
        or getattr(last, "fwd_from", None)
        or getattr(last, "via_bot_id", None)
        or restricted(last.raw_text or "")
        or input_prompt(last)
        or classify(last) != Freshness.RECENT
    ):
        raise PermissionError
    catalog = adapter.catalog
    parent = catalog.observe(last)
    if (
        not parent
        or catalog.menu(parent) != menu
        or menu in ("unclassified", "ambiguous")
    ):
        raise PermissionError
    rules = {label: Category.INFO}
    buttons = [b for row in last.buttons or [] for b in row]
    candidates = [b for b in buttons if authorized(*scope, menu, action, b, rules)]
    if len(candidates) != 1 or sum(b.data == candidates[0].data for b in buttons) != 1:
        raise PermissionError
    async with adapter.client.conversation(adapter.peer) as conv:
        guard.get()()
        await press(*scope, menu, action, candidates[0], rules)
        reply = await conv.get_response(last.id)
        guard.get()()
    if (
        reply.id <= last.id
        or reply.reply_to_msg_id != last.id
        or getattr(getattr(reply, "reply_to", None), "reply_to_peer_id", None)
        is not None
        or classify(reply) != Freshness.RECENT
    ):
        raise PermissionError
    return reply
