"""Lossless provider-independent data contracts."""

import re
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)


def decimal(v):
    if not isinstance(v, str) or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v):
        raise ValueError("plain decimal string required")
    return Decimal(v)


Amount = Annotated[Decimal, BeforeValidator(decimal)]
Positive = Annotated[Amount, Field(ge=0)]
Probability = Annotated[Amount, Field(ge=0, le=1)]
Key = Annotated[str, Field(min_length=1, max_length=256, pattern=r"\S")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    original_id: Key
    updated_at: AwareDatetime
    currency: Annotated[str, Field(pattern="^[A-Z]{3,10}$")] | None = None


class Selection(BaseModel):
    """Independent dimensions. No inference of side, period or outcome."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    label: Key
    participant: Key | None = None
    outcome: Key | None = None


class Market(Record):
    kind: Literal["market", "event"]
    url: HttpUrl
    event_id: Key | None = None
    market_id: Key | None = None
    period: Key | None = None
    line: Amount | None = None
    selection: Selection | None = None
    sport: str | None = None
    competition: str | None = None
    participants: list[Key] | None = None
    starts_at: AwareDatetime | None = None
    market_type: str | None = None
    outcomes: list[Key] | None = None
    status: str | None = None
    yes: Probability | None = None
    no: Probability | None = None
    odds: Annotated[Amount, Field(ge=1)] | None = None
    implied_probability: Probability | None = None
    liquidity: Positive | None = None
    volume: Positive | None = None
    minimum: Positive | None = None
    declared_fee: Positive | None = None
    additional_fee: Positive | None = None
    slippage: Literal["copy_only", "available", "unavailable", "unknown"] = "unknown"


class AccountRecord(Record):
    kind: Literal["balance", "position", "order", "history"]
    status: Literal["open", "closed", "pending", "completed"] | None = None
    market_id: Key | None = None
    balance: Amount | None = None
    average_price: Positive | None = None
    quantity: Positive | None = None
    fees: Positive | None = None
    transaction_ids: list[Key] | None = None
    pnl: Amount | None = None

    @model_validator(mode="after")
    def consistent(self):
        if self.kind == "position" and self.status not in ("open", "closed"):
            raise ValueError("position status")
        if self.kind == "order" and self.status not in ("pending", "completed"):
            raise ValueError("order status")
        if self.kind == "balance" and (
            self.balance is None or self.currency is None or self.status
        ):
            raise ValueError("balance")
        return self
