from datetime import datetime

import pytest

from weekly_report.fetch import fetch_messages
from weekly_report.summarize import (count_by_author, filter_since,
                                     resolve_since, top_contributors)

MSGS = fetch_messages("demo-chat")


def test_filter_since_absolute_date():
    recent = filter_since(MSGS, "2026-08-13")
    assert {m["sender"] for m in recent} == {"Carol", "Dan", "Erin"}
    assert len(recent) == 6


def test_filter_since_relative_days_uses_latest_message_as_reference():
    # 最新消息是 2026-08-15T09:00:00，往前 2 天 -> 从 08-13T09:00 起
    recent = filter_since(MSGS, "2d")
    assert {m["sender"] for m in recent} == {"Carol", "Dan", "Erin"}
    assert len(recent) == 6


def test_filter_since_relative_weeks_covers_whole_week():
    # 往前一周（08-08T09:00）覆盖全部样例数据
    assert filter_since(MSGS, "1w") == MSGS

    # 往前 3 天（08-12T09:00）从 Bob 开始
    recent = filter_since(MSGS, "3d")
    assert set(m["sender"] for m in recent) == {"Bob", "Carol", "Dan", "Erin"}


def test_filter_since_none_returns_all_messages():
    assert filter_since(MSGS, None) == MSGS
    assert filter_since(MSGS, "") == MSGS


def test_filter_since_invalid_value_raises():
    with pytest.raises(ValueError):
        resolve_since("上周", MSGS)


def test_resolve_since_accepts_iso_datetime():
    assert resolve_since("2026-08-12T09:00:00") == datetime(2026, 8, 12, 9, 0, 0)


def test_top_contributors_on_filtered_window():
    counts = count_by_author(filter_since(MSGS, "2026-08-13"))
    assert top_contributors(counts) == ["Carol", "Dan", "Erin"]