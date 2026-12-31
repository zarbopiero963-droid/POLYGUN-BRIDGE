"""Logging that refuses to emit known secret material."""

from __future__ import annotations

import logging
import json
import re

_SECRET_PATTERNS = (
    re.compile(
        r"(?i)(api[_ ]?hash|bot[_ ]?token|session|password|api[_ ]?id|otp|private[_ ]?key)\s*[:=]\s*\S+"
    ),
    re.compile(r"\b\d{5,20}:[A-Za-z0-9_-]{30,}\b"),
)


class SecretRedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = message
        for pattern in _SECRET_PATTERNS:
            redacted = pattern.sub("[REDACTED]", redacted)
        if redacted != message:
            record.msg = redacted
            record.args = ()
        return True


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("polygun_bridge")
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        handler.addFilter(SecretRedactingFilter())
        logger.addHandler(handler)
        logger.propagate = False
    return logger


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(
            {
                "timestamp": self.formatTime(record),
                "level": record.levelname,
                "event": record.getMessage(),
            }
        )
