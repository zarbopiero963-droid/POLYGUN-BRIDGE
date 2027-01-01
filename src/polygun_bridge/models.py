"""Lossless provider-independent data contracts."""

import re
from decimal import Decimal
from enum import StrEnum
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


class Freshness(StrEnum):
    RECENT = "recente"
    HISTORICAL = "storico"
    EXPIRED = "scaduto"
    UNVERIFIABLE = "con data non verificabile"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    # Only recognised numeric tokens, never the surrounding provider message.
    quoted_values: dict[
        Annotated[str, Field(pattern="^[a-z_]+$")],
        Annotated[str, Field(pattern=r"^-?\$?[0-9]+(?:\.[0-9]+)?(?:\s*(USD|¢))?$")],
    ] = Field(default_factory=dict, exclude=True)
    original_id: Key
    updated_at: AwareDatetime
    currency: Annotated[str, Field(pattern="^[A-Z]{3,10}$")] | None = None


class Selection(BaseModel):
    """Independent dimensions. No inference of side, period or outcome."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    label: Key
    participant: Key | None = None
    outcome: Key | None = None


class UnassignedQuote(Record):
    """Syntactic numeric observation only. No target can be bound or persisted."""

    kind: Literal["unassigned_quote"]
    yes: Probability | None = None
    no: Probability | None = None
    liquidity: Positive | None = None
    volume: Positive | None = None
    event_id: None = None
    market_id: None = None
    period: None = None
    line: None = None
    selection: None = None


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


class Statement(Record):
    """Aggregates without asserting individual positions or orders."""

    kind: Literal["portfolio_summary", "orders_summary"]
    total_volume: Positive | None = None
    total_pnl: Amount | None = None
    positions_value: Positive | None = None
    locked: Positive | None = None

    @model_validator(mode="after")
    def check_fields(self):
        aggregate = any(
            v is not None
            for v in (self.total_volume, self.total_pnl, self.positions_value)
        )
        if self.kind == "orders_summary":
            if self.locked is None or aggregate:
                raise ValueError("invalid order aggregate")
        elif not aggregate or self.locked is not None:
            raise ValueError("invalid portfolio aggregate")
        return self


class MarketList(Record):
    kind: Literal["market_list"]
    urls: list[HttpUrl] = Field(min_length=1, max_length=100)
