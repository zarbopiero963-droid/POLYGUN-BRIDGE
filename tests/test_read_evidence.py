"""Synthetic timestamps and direct replies. No verified market binding is available."""

import asyncio
from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock

import pytest

from polygun_bridge.database.store import Database
from polygun_bridge.mapping import normalize, save
from polygun_bridge.models import Freshness, UnassignedQuote
from polygun_bridge.polygun.freshness import classify
from polygun_bridge.polygun.response import extract
from polygun_bridge.providers import configured
from polygun_bridge.runtime import boot

NOW = datetime(2026, 1, 1, tzinfo=UTC)
URL = "https://polymarket.com/event/test"
ENV = {
    "POLYGUN_BOT_USERNAME": "synthetic",
    "POLYGUN_BOT_ID": "7",
    "POLYGUN_VISIBLE_READS": "1",
}


@pytest.mark.parametrize(
    "seconds,expected",
    [
        (-0.001, Freshness.UNVERIFIABLE),
        (0, Freshness.RECENT),
        (60, Freshness.RECENT),
        (60.001, Freshness.HISTORICAL),
        (900, Freshness.HISTORICAL),
        (900.001, Freshness.EXPIRED),
    ],
)
def test_age_boundary(seconds, expected):
    created = (NOW - timedelta(seconds=seconds)).astimezone(
        timezone(timedelta(hours=5))
    )
    assert classify(NS(date=created), now=NOW) == expected


@pytest.fixture
def scenario(tmp_path):
    db = Database(tmp_path / "db")
    try:
        router = boot(db, 1)
        router.service.resume(1)
        client = MagicMock()
        client.get_messages = AsyncMock(return_value=[])
        client.get_entity = AsyncMock(
            return_value=NS(id=7, username="synthetic", bot=True)
        )
        reg = configured(client, router.service, ENV)

        async def run(command):
            await reg.start()
            try:
                return await reg.consult(1, command)
            finally:
                await reg.shutdown()

        def consult(command, expected):
            text = asyncio.run(run(command))
            assert (
                db.execute("SELECT state FROM consultations").fetchone()[0] == expected
            )
            assert not db.execute("SELECT 1 FROM snapshots").fetchone()
            return text

        yield client, consult
    finally:
        db.close()


def response(**kwargs):
    return NS(chat_id=7, sender_id=7, out=False, id=3, **kwargs)


@pytest.mark.parametrize(
    "case,expected",
    [
        ("missing", "non verificabile"),
        ("naive", "non verificabile"),
        ("future", "non verificabile"),
        ("wrong_type", "non verificabile"),
        ("epoch", "non verificabile"),
        ("invalid_edit", "non verificabile"),
        ("early_edit", "non verificabile"),
        ("future_edit", "non verificabile"),
        ("recent_edit", "scaduto"),
        ("historical", "storico"),
        ("expired", "scaduto"),
    ],
)
def test_visible_invalid_times(scenario, case, expected):
    client, consult = scenario
    now = datetime.now(UTC)
    dates = {
        "missing": {},
        "naive": {"date": now.replace(tzinfo=None)},
        "future": {"date": now + timedelta(days=1)},
        "wrong_type": {"date": "invalid"},
        "epoch": {"date": datetime.fromtimestamp(0, UTC)},
        "invalid_edit": {"date": now, "edit_date": False},
        "early_edit": {"date": now, "edit_date": now - timedelta(seconds=1)},
        "future_edit": {"date": now, "edit_date": now + timedelta(days=1)},
        "recent_edit": {"date": now - timedelta(days=1), "edit_date": now},
        "historical": {"date": now - timedelta(minutes=2)},
        "expired": {"date": now - timedelta(hours=1)},
    }
    client.get_messages = AsyncMock(
        return_value=[response(raw_text="Tradable Balance: $912.44", **dates[case])]
    )
    text = consult("/balance", "unknown")
    assert expected in text and "912" not in text
    client.conversation.assert_not_called()


@pytest.mark.parametrize(
    "command,line",
    [
        ("/markets", URL + "\nYES: 33¢"),
        ("/orders", "Open Limit Orders: 33 USD"),
        ("/portfolio", "Total Volume: $33"),
    ],
)
def test_other_expired_screens(scenario, command, line):
    client, consult = scenario
    client.get_messages = AsyncMock(
        return_value=[
            response(raw_text=line, date=datetime.now(UTC) - timedelta(hours=1))
        ]
    )
    text = consult(command, "unknown")
    assert "scaduto" in text and URL not in text and "33" not in text


@pytest.mark.parametrize(
    "body",
    [
        "YES: 33¢",
        URL + "\nYES: 33¢\nNO: 67¢",
        URL + "\nOver 2.5 YES\nUnder 2.5 NO\nYES: 33¢",
        URL + "\nYES: 33¢\nYES: 81¢",
        URL + "\nYES: 33¢\n" + URL + "2\nNO: 67¢",
        URL + "2\nVolume: $33",
        "Liquidity: $33\nVolume: $81",
        "first half\nOver 2.5\nfull time\nYES: 33¢",
        "YES: 101¢",
    ],
)
def test_only_telegram_correlation(scenario, body):
    client, consult = scenario
    conv = client.conversation.return_value.__aenter__.return_value
    conv.send_message = AsyncMock(return_value=NS(id=2))
    conv.get_response = AsyncMock(
        return_value=response(raw_text=body, reply_to_msg_id=2, date=datetime.now(UTC))
    )
    text = consult("/markets " + URL, "correlated")
    assert "correlata" in text and "selezione" in text
    assert "33" not in text and "81" not in text
    conv.send_message.assert_awaited_once_with(URL, link_preview=False)


def test_quote_has_no_target_and_cannot_be_saved():
    raw = extract("markets", response(raw_text="YES: 33¢", date=NOW), URL)
    assert URL not in raw
    record = normalize(raw)
    assert isinstance(record, UnassignedQuote)
    assert record.market_id is None and record.selection is None
    with pytest.raises(TypeError, match="unassigned"):
        save(None, ("example", "1"), raw, "1")


def test_visible_multi_market_list_is_links_only():
    raw = extract(
        "markets", response(raw_text=f"{URL}\nYES: 33¢\n{URL}2\nNO: 67¢", date=NOW)
    )
    record = normalize(raw)
    assert record.kind == "market_list"
    assert list(map(str, record.urls)) == [URL, URL + "2"]
    assert "33" not in raw and "67" not in raw


def test_anomalous_time_overflow():
    impossible = datetime.min.replace(tzinfo=timezone(timedelta(hours=2)))
    assert classify(NS(date=impossible), now=NOW) == Freshness.UNVERIFIABLE
