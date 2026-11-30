import datetime as dt

import pytest

from weekly_report.fetch import fetch_messages, filter_since, parse_since


def test_parse_since_iso_date():
    assert parse_since("2026-08-13") == dt.datetime(2026, 8, 13)


def test_parse_since_relative_days():
    now = dt.datetime(2026, 8, 20, 12, 0, 0)
    assert parse_since("7d", now=now) == dt.datetime(2026, 8, 13, 12, 0, 0)


def test_parse_since_invalid():
    with pytest.raises(ValueError):
        parse_since("上周")


def test_filter_since_keeps_messages_on_or_after_cutoff():
    msgs = fetch_messages("demo-chat")
    kept = filter_since(msgs, "2026-08-13")
    assert len(kept) == 6
    assert {m["sender"] for m in kept} == {"Carol", "Dan", "Erin"}


def test_fetch_messages_applies_since():
    assert len(fetch_messages("demo-chat")) == 15
    assert len(fetch_messages("demo-chat", since="2026-08-14")) == 3