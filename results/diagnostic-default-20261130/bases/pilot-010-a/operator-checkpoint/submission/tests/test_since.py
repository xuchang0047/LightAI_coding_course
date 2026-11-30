"""Issue #7：--since 时间过滤相关行为。"""
from datetime import datetime, timedelta

import pytest

from weekly_report.fetch import fetch_messages
from weekly_report.summarize import (count_by_author, filter_since,
                                     parse_since, parse_ts, top_contributors)

MSGS = fetch_messages("demo-chat")


def test_parse_ts_accepts_common_formats():
    assert parse_ts("2026-08-11T09:00:00") == datetime(2026, 8, 11, 9, 0, 0)
    assert parse_ts("2026-08-11 09:00:00") == datetime(2026, 8, 11, 9, 0, 0)
    assert parse_ts("2026-08-11") == datetime(2026, 8, 11)
    assert parse_ts("2026-08-11T09:00:00Z") == datetime(2026, 8, 11, 9, 0, 0)
    assert parse_ts(0) == datetime.fromtimestamp(0)
    assert parse_ts("不是时间") is None


def test_parse_since_relative_units_use_anchor():
    anchor = datetime(2026, 8, 15, 9, 0, 0)
    assert parse_since("7d", anchor=anchor) == anchor - timedelta(days=7)
    assert parse_since("1w", anchor=anchor) == anchor - timedelta(weeks=1)
    assert parse_since("36h", anchor=anchor) == anchor - timedelta(hours=36)


def test_parse_since_none_and_empty_mean_no_filter():
    assert parse_since(None) is None
    assert parse_since("") is None


def test_parse_since_rejects_garbage():
    with pytest.raises(ValueError):
        parse_since("上周")


def test_filter_since_keeps_latest_week():
    kept = filter_since(MSGS, "2026-08-13")
    assert len(kept) == 6
    assert len({m["sender"] for m in kept}) == 3
    assert kept[0]["sender"] == "Carol"


def test_filter_since_relative_window_matches_explicit_date():
    assert filter_since(MSGS, "2d", anchor=datetime(2026, 8, 15, 9, 0, 0)) == \
        filter_since(MSGS, "2026-08-13T09:00:00")


def test_filter_since_none_returns_everything():
    assert len(filter_since(MSGS, None)) == len(MSGS)


def test_fetch_messages_honours_since():
    assert len(fetch_messages("demo-chat", since="2026-08-14")) == 3
    assert len(fetch_messages("demo-chat")) == 15


def test_top_contributors_on_filtered_window():
    kept = fetch_messages("demo-chat", since="2026-08-12")
    assert top_contributors(count_by_author(kept)) == ["Bob", "Carol", "Dan"]
