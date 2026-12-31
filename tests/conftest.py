import pytest
from hashlib import sha256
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
