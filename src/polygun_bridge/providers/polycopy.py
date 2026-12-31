"""Reserved identity only. No factory or executable integration."""

from .base import Manifest, Capability

manifest = Manifest(
    id="polycopy",
    name="PolyCopy",
    adapter="unavailable",
    mapping="unverified",
    capabilities={
        k: Capability() for k in ("markets", "balance", "portfolio", "orders")
    },
    limits=("In valutazione",),
)
