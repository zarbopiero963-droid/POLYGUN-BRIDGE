"""Recheck the current consultation after awaits and before outbound I/O."""

from collections.abc import Callable
from contextvars import ContextVar

guard: ContextVar[Callable[[], None]] = ContextVar("consultation_guard")
