"""Access checks shared by the baseline and the integrated runtime."""

import pytest

from polygun_bridge.security.access import AccessDenied, assert_owner, secret_file_mode


@pytest.mark.parametrize(
    "actor,owner",
    [
        (None, 7),
        (7, None),
        (0, 0),
        (-7, -7),
        (True, 1),
        (1, True),
        ("7", 7),
        (7.5, 7),
        (8, 7),
    ],
)
def test_invalid_identity(actor, owner):
    with pytest.raises(AccessDenied):
        assert_owner(actor, owner)


def test_positive_telegram_id():
    assert_owner(2**40, 2**40)


@pytest.mark.parametrize("mode", [0o600, 0o400, 0o100600])
def test_owner_only(mode):
    assert secret_file_mode(mode)


@pytest.mark.parametrize("mode", [0o640, 0o604, 0o700, 0o4600, 0o2600, 0o1600, 0o777])
def test_excess_permissions(mode):
    assert not secret_file_mode(mode)
