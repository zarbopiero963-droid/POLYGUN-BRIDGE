from hashlib import sha256

import pytest

from polygun_bridge.security import inline


@pytest.fixture
def reviewed_fixture(monkeypatch):
    monkeypatch.setattr(
        inline,
        "_REVIEWED",
        frozenset(
            {
                (
                    "polygun",
                    7,
                    "3",
                    "dashboard",
                    "balance",
                    "Wallet",
                    sha256(b"test").hexdigest(),
                )
            }
        ),
    )


@pytest.fixture
def reviewed_read(monkeypatch):
    monkeypatch.setattr(
        inline,
        "_REVIEWED",
        frozenset(
            (
                "polygun",
                7,
                "4",
                "dashboard" if value == b"Wallet" else "unclassified",
                "balance",
                "Wallet",
                sha256(value).hexdigest(),
            )
            for value in (b"offline", b"offline1", b"Wallet")
        ),
    )
