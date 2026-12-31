"""Known PolyGun fee notes. Values are not immutable (README section 9)."""

from __future__ import annotations

from decimal import Decimal

MIN_ORDER_USD = Decimal("1.10")
STANDARD_FEE_RATE = Decimal("0.01")
POSSIBLE_REDUCED_BUY_FEE_RATE = Decimal("0.005")
REDUCED_FEE_PRICE_ABOVE = Decimal("0.90")
FEE_NOTE = (
    "Standard fee is added to the order amount and is not rounded, per PolyGun support. "
    "Polymarket fees also exist under the on-chain label PolyGun Fees. "
    "Reduced-fee conditions, network costs and slippage tolerance are NOT confirmed."
)


def theoretical_standard_cost(amount: Decimal) -> Decimal:
    if amount < MIN_ORDER_USD:
        raise ValueError("below communicated minimum")
    return amount + (amount * STANDARD_FEE_RATE)
