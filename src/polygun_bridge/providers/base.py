from datetime import date
from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from ..models import Freshness, Key


class UnverifiedButton(RuntimeError):
    """An observed control has no authenticated callback binding."""


class State(StrEnum):
    YES = "SUPPORTATA"
    NO = "NON SUPPORTATA"
    PARTIAL = "PARZIALMENTE SUPPORTATA"
    UNKNOWN = "NON VERIFICATA"
    DOWN = "TEMPORANEAMENTE NON DISPONIBILE"


class Evidence(StrEnum):
    DOC = "documentazione ufficiale"
    SUPPORT = "supporto"
    TEST = "test sintetico"
    LIVE = "collaudo autentico"
    OBSERVED = "formato osservato, semantica da verificare"


class Capability(BaseModel):
    state: State = State.UNKNOWN
    evidence: tuple[Evidence, ...] = ()
    verified_on: date | None = None
    requires_argument: bool = False


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern="^[a-z][a-z0-9_]{0,40}$")
    name: Key
    adapter: Key
    mapping: Key
    telegram_id: int | None = Field(default=None, gt=0, strict=True)
    minimum: str | None = Field(default=None, pattern=r"^\d+(?:\.\d+)?$")
    docs: HttpUrl | None = None
    capabilities: dict[str, Capability]
    limits: tuple[str, ...] = ()
    views: dict[str, Literal["markets", "balance", "portfolio", "orders"]] = {}
    menus: dict[str, tuple[str, ...]] = {}
    formats: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    verified_on: date | None = None


class Result(BaseModel):
    freshness: Freshness | None = None
    state: Literal["received", "unknown", "missing", "changed", "correlated"]
    payload: str | None = None


class Adapter(Protocol):
    manifest: Manifest

    async def connect(self) -> None: ...
    async def close(self) -> None: ...
    async def read(self, action: str, argument: str | None) -> Result: ...
