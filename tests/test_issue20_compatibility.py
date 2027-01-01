"""Characterization only. A link match does not resolve a selection (#20)."""

from polygun_bridge.parsers.messages import parse_message

LINK = "https://polymarket.com/event/test"


def test_compact_has_no_structured_selection():
    parsed = parse_message(LINK + " Over 2.5 YES")
    assert parsed.fields == {
        "url": LINK,
        "https": LINK.removeprefix("https:") + " Over 2.5 YES",
    }
    assert parsed.reason == "market_link"


def test_issue_example_is_outside_url_allowlist():
    signal = """URL: https://polymarket.com/it/sports/test
Market: Total Goals
Selection: Over 2.5
Outcome: YES
Amount: 5 USD
Order: Limit
Max Price: 0.65"""
    assert parse_message(signal).status == "rejected"
    assert parse_message(signal.replace("it/sports", "event")).fields == {"url": LINK}


def test_json_outcome_is_not_validated():
    parsed = parse_message('{"url":"' + LINK + '","outcome":"ambiguous"}', fmt="json")
    assert parsed.fields["outcome"] == "ambiguous"
    assert parsed.reason == "market_link"
