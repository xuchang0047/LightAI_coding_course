import datetime as dt

import pytest

from weekly_report.fetch import fetch_messages
from weekly_report.summarize import filter_since, parse_since


NOW = dt.datetime(2026, 8, 15, 12, 0, 0)


def test_filter_since_keeps_only_recent_messages():
    msgs = fetch_messages("demo-chat")
    recent = filter_since(msgs, "2026-08-13")
    assert [m["sender"] for m in recent] == ["Carol"] * 3 + ["Dan"] * 2 + ["Erin"]


def test_filter_since_none_returns_all():
    msgs = fetch_messages("demo-chat")
    assert len(filter_since(msgs, None)) == len(msgs)


def test_filter_since_relative_week():
    msgs = [
        {"sender": "A", "ts": "2026-08-01T09:00:00", "text": "老消息"},
        {"sender": "B", "ts": "2026-08-14T09:00:00", "text": "新消息"},
    ]
    assert [m["sender"] for m in filter_since(msgs, "1w", now=NOW)] == ["B"]


def test_filter_since_keeps_messages_without_ts():
    msgs = [{"sender": "A", "text": "没有时间"}]
    assert filter_since(msgs, "2026-08-13") == msgs


def test_parse_since_accepts_shapes():
    assert parse_since("2026-08-13") == dt.datetime(2026, 8, 13)
    assert parse_since("2026-08-13T09:30:00") == dt.datetime(2026, 8, 13, 9, 30)
    assert parse_since("7d", now=NOW) == NOW - dt.timedelta(days=7)
    assert parse_since(dt.date(2026, 8, 13)) == dt.datetime(2026, 8, 13)


def test_parse_since_rejects_garbage():
    with pytest.raises(ValueError):
        parse_since("上周")


def test_fetch_messages_accepts_since():
    msgs = fetch_messages("demo-chat", since="2026-08-15")
    assert [m["sender"] for m in msgs] == ["Erin"]