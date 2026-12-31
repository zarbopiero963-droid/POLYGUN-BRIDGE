"""Known PolyGun fee notes. Values are not immutable (README section 9)."""

from __future__ import annotations

from decimal import Decimal

MIN_ORDER_USD = Decimal("1.10")
STANDARD_FEE_RATE = Decimal("0.01")
REDUCED_BUY_FEE_RATE = Decimal("0.005")
REDUCED_FEE_PRICE_ABOVE = Decimal("0.90")
FEE_NOTE = (
    "Standard fee is added to the order amount and is not rounded, per PolyGun support. "
    "Polymarket fees also exist under the on-chain label PolyGun Fees. "
    "Support reports reduced buys above 0.90 and copy-only slippage settings. Network costs unknown."
)


def theoretical_standard_cost(amount: Decimal) -> Decimal:
    if amount < MIN_ORDER_USD:
        raise ValueError("below communicated minimum")
    return amount + (amount * STANDARD_FEE_RATE)


def support_fee(amount: Decimal, price: Decimal, *, buy: bool) -> Decimal:
    """README §9 scenario only. Excludes Polymarket and network charges."""
    if (
        not amount.is_finite()
        or amount < MIN_ORDER_USD
        or not price.is_finite()
        or not 0 < price <= 1
    ):
        raise ValueError
    return amount * (
        REDUCED_BUY_FEE_RATE
        if buy and price > REDUCED_FEE_PRICE_ABOVE
        else STANDARD_FEE_RATE
    )
