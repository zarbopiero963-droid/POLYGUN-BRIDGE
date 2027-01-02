"""Local vocabulary, never a provider capability list."""

import re
from decimal import Decimal
from typing import Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from ..models import Selection
from ..security.inline import prohibited, sensitive

TOTALS = {
    "over under",
    "total goals",
    "total points",
    "total games",
    "total sets",
    "total runs",
    "total hits",
}
SIDES = {"home", "away", "draw"}
MARKETS = {
    **{k: {"over", "under"} for k in TOTALS},
    "moneyline": SIDES | {"win"},
    "home win": {"home"},
    "away win": {"away"},
    "draw": {"draw"},
    "btts": {"btts"},
    "exact score": set(),
    "spread": {"home", "away", "spread"},
    "handicap": {"home", "away", "handicap"},
    "player points": {"over", "under"},
    "player goals": {"over", "under"},
    "player prop": {"over", "under", "proposition"},
    "non sport": {"proposition"},
}
ITALIAN = {
    "casa": "home",
    "ospite": "away",
    "pareggio": "draw",
    "vittoria": "win",
    "più di": "over",
    "meno di": "under",
}
LABELS = set.union(*MARKETS.values())
PERIODS = {
    "primo tempo": "first half",
    "secondo tempo": "second half",
    "intero evento": "full",
}
FIELDS = {
    "url",
    "event",
    "market",
    "selection",
    "participant",
    "period",
    "line",
    "outcome",
    "amount",
    "order",
    "price",
    "max price",
    "decimal odds",
    "american odds",
    "timestamp",
    "sport",
    "competition",
}
IT_FIELDS = {
    "evento": "event",
    "mercato": "market",
    "selezione": "selection",
    "partecipante": "participant",
    "periodo": "period",
    "linea": "line",
    "esito": "outcome",
    "importo": "amount",
    "ordine": "order",
    "prezzo": "price",
    "prezzo massimo": "max price",
    "quota decimale": "decimal odds",
    "quota americana": "american odds",
    "competizione": "competition",
}


def number(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", value
    ):
        raise ValueError("number")
    return Decimal(value)


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    provider: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_]{0,40}$")
    account: str | None = Field(default=None, pattern=r"^[1-9][0-9]{0,18}$")
    template: str | None = Field(default=None, max_length=40)
    notify: bool = True
    separator: Literal["|", ";", ",", "·"] = "|"
    columns: list[str] = Field(default_factory=list, max_length=18)
    prefix: str | None = Field(default=None, pattern=r"^#?[A-Za-z_]{1,24}$")
    sport: str | None = Field(default=None, pattern=r"^[A-Za-z ]{1,32}$")
    language: Literal["auto", "it", "en"] = "auto"
    aliases: dict[str, str] = Field(default_factory=dict, max_length=24)
    fields: dict[str, str] = Field(default_factory=dict, max_length=24)
    amount: Decimal | None = None
    order: Literal["market", "limit"] | None = None
    max_price: Decimal | None = None
    ttl: int = Field(default=3600, ge=1, le=3600)
    dedup: Literal["exact", "semantic"] = "exact"
    precedence: Literal["message", "reject"] = "message"

    @field_serializer("amount", "max_price")
    def serialize_number(self, v):
        return format(v, "f") if v is not None else None

    @field_validator("amount", "max_price", mode="before")
    @classmethod
    def numeric(cls, v):
        return None if v is None else number(v)

    @model_validator(mode="after")
    def check(self):
        if self.columns and (
            len(self.columns) != len(set(self.columns))
            or not {"url", "selection", "outcome"} <= set(self.columns) <= FIELDS
        ):
            raise ValueError
        if (self.provider is None) != (
            self.account is None
        ) or self.provider == "polycopy":
            raise ValueError
        if any(
            prohibited(v) or not v.strip()
            for v in (self.prefix, self.sport)
            if v is not None
        ):
            raise ValueError
        if (
            self.amount is not None
            and self.amount <= 0
            or self.max_price is not None
            and not 0 < self.max_price <= 1
        ):
            raise ValueError
        for mapping, allowed, reserved in [
            (self.aliases, LABELS, LABELS | ITALIAN.keys() | {"yes", "no", "si", "sì"}),
            (self.fields, FIELDS, FIELDS | IT_FIELDS.keys()),
        ]:
            for key, target in mapping.items():
                if (
                    key in reserved
                    or set(key.split())
                    & {"yes", "no", "or", "o", "oppure", "and", "not", "non"}
                    or key != key.casefold()
                    or target not in allowed
                    or not re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+){0,3}", key)
                    or len(key) > 40
                    or sensitive(key)
                    or prohibited(key)
                ):
                    raise ValueError("alias")
        return self


class Signal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    url: str
    event: str | None = None
    sport: str | None = None
    competition: str | None = None
    market: str | None = None
    period: str | None = None
    line: Decimal | None = None
    selection: Selection
    amount: Decimal | None = None
    order: Literal["market", "limit"] | None = None
    price: Decimal | None = None
    max_price: Decimal | None = None
    decimal_odds: Decimal | None = None
    american_odds: Decimal | None = None
    expires: AwareDatetime


def policy(db, source_id):
    return Policy.model_validate_json(db.get_setting(f"signals/{source_id}", "{}"))
