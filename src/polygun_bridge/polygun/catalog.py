"""Documented PolyGun controls and passive classifications.

Source: https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/navigating-the-telegram-polygun-bot
No undocumented trade command is defined here. Button text must match exactly.
"""

from __future__ import annotations

from ..security.inline import Category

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


# Classification only. These labels do not establish routes or bindings.
RULES = {
    **dict.fromkeys(
        (
            "Markets",
            "Search Markets",
            "Portfolio",
            "Wallet",
            "Limit Orders",
            "View",
            "Help",
            "Help & FAQs",
            "Referrals",
            "Mercati",
            "Portafoglio",
            "Aiuto",
        ),
        Category.INFO,
    ),
    **dict.fromkeys(
        (
            "Full",
            "Open",
            "Closed",
            "Prev",
            "Next",
            "Refresh",
            "Back",
            "Avanti",
            "Indietro",
            "Aggiorna",
        ),
        Category.NAV,
    ),
    **dict.fromkeys(
        ("Settings", "English", "Impostazioni", "AutoPilot", "TP/SL"), Category.CONFIG
    ),
    **dict.fromkeys(
        (
            "Copy Trade",
            "Parlays",
            "Perps",
            "Smart Wallets",
            "Casino",
            "Buy",
            "Sell",
            "Buy Yes",
            "Buy No",
            "Limit Yes",
            "Limit No",
        ),
        Category.OWNER,
    ),
}
