"""Offline signal contract. All IDs, quotes and mappings are synthetic."""

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace as NS

import pytest

from polygun_bridge.database.store import Database
from polygun_bridge.mapping import normalize, save
from polygun_bridge.parsers.signals import parse
from polygun_bridge.providers.base import Capability, Evidence, Manifest, State
from polygun_bridge.providers.polygun import Provider
from polygun_bridge.providers.registry import Registry
from polygun_bridge.queue.intake import Intake
from polygun_bridge.runtime import boot
from polygun_bridge.signals.contract import Policy, Signal
from polygun_bridge.signals.resolution import resolve

URL = "https://polymarket.com/it/sports/demo/match"
SHORT = URL + " + Over 2.5 YES"
STANDARD = f"""URL: {URL}
Market: Total Goals
Selection: Over 2.5
Outcome: YES
Amount: 5 USD
Order: Limit
Max Price: 0.65"""


def read(body=SHORT, fmt="auto", **options):
    return parse(body, fmt, Policy(**options), datetime.now(UTC))


@pytest.fixture
def router(tmp_path):
    db = Database(tmp_path / "local")
    router = boot(db, 1)
    router.handle(1, "/resume")
    for chat in (-1, -2):
        router.handle(1, f"/sources add {chat} public_channel test")
    yield router
    db.close()


def send(r, body=SHORT, mid=1, chat="-1"):
    return Intake(r.db, r.sources).accept(
        body=body, telegram_message_id=mid, source_telegram_id=chat
    )


def test_standard(router):
    result = send(router, STANDARD)
    assert result["state"] == "suspended"
    assert result["fields"]["selection"] == {"label": "over", "outcome": "YES"}
    assert result["fields"]["market"] == "total goals"
    assert "amount = 5 USD" in router.handle(1, "/signal 1")
    assert "/signal ID" in router.handle(1, "/signal")
    assert not router.db.execute("SELECT * FROM consultations").fetchall()
    assert not Provider.verified_signal_markets
    assert router.handle(1, "/signal 999") == "Operazione rifiutata"


@pytest.mark.parametrize(
    "body",
    [
        SHORT + " NO",
        SHORT.replace("YES", "maybe"),
        SHORT + " " + URL,
        URL + " over YES",
        URL + " home or away YES",
        SHORT.replace("2.5", "2,5"),
        SHORT.replace("2.5", "-1"),
        SHORT.replace("2.5", "2.5555555555555"),
        STANDARD + "\nEsito: NO",
        STANDARD + "\nLine: 2.5",
        STANDARD + "\nPeriod: later",
        STANDARD + "\nTimestamp: 2020-01-01",
        STANDARD + "\nPrice: 0.66",
        STANDARD + "\nPrice: 0",
        STANDARD + "\nAmerican Odds: 125",
        STANDARD + "\nDecimal Odds: 1",
        STANDARD + "\nDecimal Odds: 2\nPrice: 0.5",
        STANDARD.replace("5 USD", "1e5"),
        STANDARD.replace("5 USD", "-1"),
        STANDARD.replace("5 USD", "NaN"),
        STANDARD.replace("5 USD", "5 EUR"),
        STANDARD.replace("0.65", "1.01"),
        STANDARD.replace("Total Goals", "Moneyline"),
        STANDARD.replace("Total Goals", "Player points"),
        STANDARD.replace("Limit", "buy"),
        STANDARD.replace("URL:", "unknown:"),
        STANDARD.replace("Outcome: YES", ""),
        SHORT.replace(".com", ".com.evil"),
        SHORT.replace("/it/", "/it/../"),
        SHORT.replace("/demo", "/%2e"),
        SHORT.replace("match", "match?x"),
        '{"url":"' + URL + '","outcome":"YES","outcome":"NO","selection":"home"}',
    ],
)
def test_bad(body):
    assert read(body).status == "rejected"


@pytest.mark.parametrize(
    "expr,label",
    [
        ("scelgo più di 2.5 NO", "over"),
        ("I choose under 3 YES", "under"),
        ("pareggio YES", "draw"),
        ("BTTS NO", "btts"),
        ("ospite YES", "away"),
        ("casa YES", "home"),
    ],
)
def test_natural(expr, label):
    choice = read(URL + " " + expr, "natural").fields["selection"]
    assert choice == {"label": label, "outcome": expr.split()[-1]}


@pytest.mark.parametrize(
    "sport,market,selection,period",
    [
        ("tennis", "total games", "under 10.5", "set 1"),
        ("basketball", "total points", "over 2", "quarter 3"),
        ("baseball", "total runs", "over 4", "inning 1"),
        ("hockey", "handicap", "home -1.5", "period 2"),
        ("football", "exact score", "2-1", "first half"),
        ("football", "spread", "away +1", "second half"),
        ("football", "moneyline", "draw", "full"),
        ("football", "home win", "home", "primo tempo"),
        ("football", "away win", "away", "secondo tempo"),
        ("basketball", "player points", "over 9", "full"),
        ("other", "non sport", "proposition", "full"),
    ],
)
def test_vocabulary(sport, market, selection, period):
    data = {
        "url": URL,
        "sport": sport,
        "market": market,
        "selection": selection,
        "period": period,
        "outcome": "NO",
        "participant": "Demo",
    }
    result = read(json.dumps(data), "json")
    assert result.reason == "unverified_market"
    assert result.fields["selection"]["outcome"] == "NO"
    assert result.fields["market"] == market


@pytest.mark.parametrize(
    "key,value",
    [
        ("decimal odds", "2.123456789012"),
        ("american odds", "+150"),
        ("american odds", "-110"),
        ("price", "0.25"),
    ],
)
def test_numbers(key, value):
    parsed = read(STANDARD + "\n" + key + ": " + value)
    assert Decimal(parsed.fields[key.replace(" ", "_")]) == Decimal(value)


def test_settings(router):
    with pytest.raises(PermissionError):
        router.handle(2, "/signals -1 {}")
    router.handle(1, "/sources format -1 standard")
    cmd = '/signals -1 {"fields":{"pick":"selection"},"aliases":{"sopra":"over"},"amount":"4","order":"market","ttl":90}'
    assert '"ttl":90' in router.handle(1, cmd)
    body = f"URL: {URL}\nPick: Sopra 2.5\nEsito: NO"
    assert send(router, body)["fields"]["amount"] == "4"
    assert send(router, body, chat="-2")["state"] == "rejected"
    assert send(router, SHORT, mid=2)["state"] == "rejected"
    assert send(router, STANDARD, mid=3)["fields"]["amount"] == "5"
    router.handle(1, '/signals -1 {"precedence":"reject"}')
    assert send(router, STANDARD + "\nSport: tennis", mid=4)["state"] == "rejected"
    router.handle(1, "/sources off -1")
    assert router.handle(1, "/signal 1") == "Operazione rifiutata"
    assert send(router)["state"] == "rejected"


@pytest.mark.parametrize(
    "config",
    [
        '{"amount":3.1}',
        '{"amount":"0"}',
        '{"max_price":"1.01"}',
        '{"ttl":3601}',
        '{"ttl":true}',
        '{"ttl":10,"ttl":11}',
        '{"aliases":{"no":"over"}}',
        '{"fields":{"url":"order"}}',
        '{"dedup":"off"}',
        '{"aliases":{"x":"unknown"}}',
        '{"strange":"value"}',
    ],
)
def test_bad_settings(router, config):
    assert router.handle(1, "/signals -1 " + config) == "Operazione rifiutata"
    assert '"ttl":3600' in router.handle(1, "/signals -1")


def test_conflict():
    assert read(STANDARD, max_price="0.60").status == "rejected"
    assert read(STANDARD, order="market", precedence="reject").status == "rejected"
    assert read(SHORT, order="limit").status == "rejected"
    assert read(URL + " più di 2.5 YES", language="en").status == "rejected"


def test_time():
    now = datetime.now(UTC)
    for delta in (-61, -60, 1):
        stamp = now + timedelta(seconds=delta)
        assert parse(SHORT, "auto", Policy(ttl=60), stamp, now).reason == "stale"
        assert not parse(
            STANDARD + "\nTimestamp: " + stamp.isoformat(),
            "auto",
            Policy(ttl=60),
            now,
            now,
        ).fields


def test_persistence(router):
    router.handle(1, '/signals -1 {"dedup":"semantic","max_price":"0.000000000001"}')
    send(router)
    db = Database(router.db.path)
    try:
        r = boot(db, 1)
        assert "0.000000000001" in r.handle(1, "/signals -1")
        assert "unverified_market" in r.handle(1, "/signal 1")
        assert send(r, URL + " Over 2.50 YES", 2)["state"] == "duplicate"
        assert send(r, SHORT, chat="-2")["state"] == "suspended"
        assert send(r, SHORT.replace("YES", "NO"), 3)["state"] == "suspended"
        assert send(r, SHORT.replace("YES", "NO"))["state"] == "duplicate"
        assert "edited" in r.handle(1, "/signal 1")
    finally:
        db.close()


def test_edit_before_original(router):
    intake = Intake(router.db, router.sources)
    intake.edited("-1", 1)
    assert send(router)["state"] == "duplicate"
    send(router, URL, 2)
    router.handle(1, "/pause")
    intake.edited("-1", 2)
    assert "edited" in router.handle(1, "/signal 1")


def snapshot(**kwargs):
    return json.dumps(
        {
            "kind": "market",
            "original_id": "sample",
            "event_id": "event",
            "market_id": "id",
            "updated_at": datetime.now(UTC).isoformat(),
            "url": URL,
            "status": "open",
            "market_type": "total goals",
            "line": "2.5",
            "selection": {"label": "over", "outcome": "YES"},
            "outcomes": ["YES", "NO"],
            "currency": "USD",
            "yes": "0.5",
            "no": "0.5",
        }
        | kwargs
    )


def match(*items):
    signal = Signal.model_validate_json(json.dumps(read(STANDARD).fields))
    return resolve(
        signal,
        [normalize(snapshot(**item)) for item in items],
        datetime.now(UTC),
        {"total goals"},
    )


@pytest.mark.parametrize(
    "change",
    [
        {"status": "closed"},
        {"event_id": None},
        {"market_id": None},
        {"market_type": "total points"},
        {"line": "3.5"},
        {"period": "second half"},
        {"outcomes": ["NO"]},
        {"selection": {"label": "over", "outcome": "NO"}},
        {"selection": {"label": "over", "outcome": "YES", "participant": "team"}},
        {"updated_at": "2000-01-01T00:00:00Z"},
        {"url": URL + "a"},
        {"minimum": "6"},
        {"yes": "0.66"},
    ],
)
def test_mismatch(change):
    assert match(change) != "matched"


def test_exact():
    assert match({}) == "matched"
    assert match({}, {"market_id": "other"}) == "ambiguous"
    assert match() == "unverified_market"


def test_scoped_review(router):
    registry = router.registry = Registry(router.service)
    m = Manifest(
        id="demo",
        name="demo",
        adapter="1",
        mapping="1",
        docs="https://example.org",
        capabilities={
            "markets": Capability(state=State.YES, evidence=(Evidence.TEST,))
        },
    )
    adapter = NS(manifest=m, verified_signal_markets={"total goals"})
    registry.register(adapter)
    registry.slots["demo"].connected = True
    send(router, STANDARD)
    assert "unverified_market" in router.handle(1, "/signal 1")
    for provider, account, mapping in [
        ("demo", "2", "1"),
        ("other", "1", "1"),
        ("demo", "1", "2"),
    ]:
        with router.db._conn:
            router.db.execute(
                "INSERT OR IGNORE INTO provider_accounts(provider,account) VALUES(?,?)",
                (provider, account),
            )
            router.db.execute(
                "INSERT INTO mappings(provider,account,version,manifest) VALUES(?,?,?,'{}')",
                (provider, account, mapping),
            )
        save(router.db, (provider, account), snapshot(), mapping)
    assert "unverified_market" in router.handle(1, "/signal 1")
    save(router.db, ("demo", "1"), snapshot(), "1")
    assert "matched" in router.handle(1, "/signal 1")
    save(router.db, ("demo", "1"), snapshot(status="closed"), "1")
    assert "unverified_market" in router.handle(1, "/signal 1")
    assert not router.db.execute("SELECT * FROM consultations").fetchall()


def test_restored(router, tmp_path):
    from polygun_bridge.cli import main
    from polygun_bridge.security.archive import backup, restore

    router.handle(1, '/signals -1 {"amount":"3.25"}')
    send(router)
    key = tmp_path / "key"
    main(["keygen", str(key)])
    backup(router.db.path, tmp_path / "copy", key)
    restore(tmp_path / "copy", tmp_path / "restored", key)
    db = Database(tmp_path / "restored")
    try:
        r = boot(db, 1)
        assert r.service.status()["paused"]
        assert "3.25" in r.handle(1, "/signals -1")
        assert "3.25 USD" in r.handle(1, "/signal 1")
    finally:
        db.close()


def test_url_alias_and_scope():
    payload = {"link_id": URL, "selection": "home", "outcome": "NO"}
    assert read(json.dumps(payload), "json:link_id").reason == "unverified_market"
    assert read(json.dumps(payload), "json:other").status == "rejected"
    assert read(STANDARD.replace("/it/", "/es/")).reason == "unverified_market"


def test_partial(router):
    assert (
        send(router, f"URL: {URL}\nMarket: Total Goals")["reason"]
        == "incomplete_signal"
    )
    assert (
        send(router, SHORT.replace("match", "match" + "long-name-" * 6), 2)["reason"]
        == "unverified_market"
    )
    assert (
        send(router, SHORT + "\npassword: private", 3)["reason"] == "restricted_content"
    )


def test_event_time_and_selection():
    now = datetime.now(UTC)
    sig = Signal.model_validate_json(json.dumps(read(STANDARD + "\nEvent: abc").fields))
    for market in [
        snapshot(event_id="different"),
        snapshot(event_id="abc", updated_at=(now + timedelta(seconds=30)).isoformat()),
    ]:
        assert (
            resolve(sig, [normalize(market)], now, {"total goals"})
            == "unverified_market"
        )
    assert resolve(sig, [], sig.expires, {"total goals"}) == "stale"


def test_expiry_after_receipt(router):
    send(router)
    with router.db._conn:
        router.db.execute(
            """UPDATE extracted SET payload_json=json_set(payload_json,'$.expires','2000-01-01T00:00:00Z')"""
        )
    assert "stale" in router.handle(1, "/signal 1")
    assert not router.db.execute("SELECT * FROM consultations").fetchall()


def test_compact_is_not_a_default_market():
    signal = Signal.model_validate_json(json.dumps(read().fields))
    assert signal.market is None
    ids = {}
    now = datetime.now(UTC)
    first = normalize(snapshot(updated_at=now.isoformat()))
    second = normalize(snapshot(updated_at=now.isoformat(), market_type="total points"))
    assert (
        resolve(signal, [first, second], now, {"total goals"}, identity=ids)
        == "ambiguous"
    )
    assert not ids
    assert resolve(signal, [first], now, set(), identity=ids) == "unverified_market"
    assert resolve(signal, [first], now, {"total goals"}, identity=ids) == "matched"
    assert ids == {"event_id": "event", "market_id": "id", "market": "total goals"}
