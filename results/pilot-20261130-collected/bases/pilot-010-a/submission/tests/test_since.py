from datetime import datetime

from weekly_report.fetch import fetch_messages
from weekly_report.summarize import filter_since


def test_fetch_without_since_returns_everything():
    assert len(fetch_messages("demo-chat")) == 15


def test_fetch_since_filters_old_messages():
    msgs = fetch_messages("demo-chat", since="2026-08-13")
    assert len(msgs) == 6
    assert {m["sender"] for m in msgs} == {"Carol", "Dan", "Erin"}


def test_fetch_since_accepts_datetime():
    msgs = fetch_messages("demo-chat", since=datetime(2026, 8, 14, 9, 1))
    assert [m["sender"] for m in msgs] == ["Dan", "Erin"]


def test_filter_since_none_is_noop():
    msgs = fetch_messages("demo-chat")
    assert filter_since(msgs, None) == msgs


def test_filter_since_drops_messages_without_ts():
    msgs = [{"sender": "A", "ts": "2026-08-20T00:00:00", "text": "x"},
            {"sender": "B", "text": "no ts"}]
    assert [m["sender"] for m in filter_since(msgs, "2026-08-01")] == ["A"]