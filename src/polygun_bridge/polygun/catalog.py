"""Documented PolyGun menu labels only.

Source: https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/navigating-the-telegram-polygun-bot
No undocumented trade command is defined here. Button text must match exactly.
"""

from __future__ import annotations

DOCUMENTED_BUTTONS = (
    "Search Markets",
    "Portfolio",
    "Limit Orders",
    "Wallet",
    "Community Chat",
    "Refresh",
    "Referrals",
    "Settings",
    "Help & FAQs",
)

INFO_ACTIONS = {
    "markets": "Search Markets",
    "portfolio": "Portfolio",
    "orders": "Limit Orders",
    "balance": "Wallet",
    "settings": "Settings",
    "refresh": "Refresh",
}


class MenuMismatch(RuntimeError):
    """Raised when PolyGun does not present the documented button."""


class LiveTradeRefused(RuntimeError):
    """The bridge never submits a live order by itself."""


def require_button(label: str) -> str:
    if label not in DOCUMENTED_BUTTONS:
        raise MenuMismatch(f"undocumented PolyGun control: {label}")
    return label


from ..security.inline import Category

# Labels from the dashboard, Buying Positions and Managing your Portfolio.
RULES = {
    **dict.fromkeys(
        (
            "Search Markets",
            "Portfolio",
            "Wallet",
            "Limit Orders",
            "View",
            "Help & FAQs",
        ),
        Category.INFO,
    ),
    **dict.fromkeys(
        ("Full", "Open", "Closed", "Prev", "Next", "Refresh"), Category.NAV
    ),
    "Settings": Category.CONFIG,
    **dict.fromkeys(
        ("Buy", "Sell", "Buy Yes", "Buy No", "Limit Yes", "Limit No"), Category.OWNER
    ),
}
