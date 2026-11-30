import pytest

from weekly_report.summarize import (collect_topics, count_by_author,
                                     count_words, filter_since, message_time,
                                     parse_since, top_contributors)
from weekly_report.fetch import fetch_messages

MSGS = fetch_messages("demo-chat")


def test_count_by_author():
    counts = count_by_author(MSGS)
    assert counts["Alice"] == 5
    assert counts["Erin"] == 1


def test_top_contributors_is_most_active_first():
    counts = count_by_author(MSGS)
    assert top_contributors(counts) == ["Alice", "Bob", "Carol"]


def test_top_contributors_respects_n():
    counts = count_by_author(MSGS)
    assert top_contributors(counts, n=1) == ["Alice"]
    assert top_contributors(counts, n=10) == ["Alice", "Bob", "Carol", "Dan", "Erin"]
    assert top_contributors({}) == []


def test_collect_topics():
    topics = collect_topics(MSGS)
    assert topics["发布"] == 3


def test_count_words_is_positive():
    assert all(v > 0 for v in count_words(MSGS).values())


def test_parse_since_accepts_absolute_formats():
    assert parse_since("2026-08-11").year == 2026
    assert parse_since("2026-08-11T09:00:00").hour == 9
    assert parse_since("2026-08-11 09:00:00").minute == 0


def test_parse_since_supports_relative_durations():
    week = parse_since("7d")
    # 2 周前比 1 周前再早 7 天；36h 前比 7 天前晚 132 小时
    assert (week - parse_since("2w")).total_seconds() == pytest.approx(7 * 86400, abs=5)
    assert (week - parse_since("36h")).total_seconds() == pytest.approx(-132 * 3600, abs=5)


def test_parse_since_rejects_garbage():
    with pytest.raises(ValueError):
        parse_since("上周")
    with pytest.raises(ValueError):
        parse_since("")


def test_filter_since_keeps_recent_messages():
    kept = filter_since(MSGS, "2026-08-13")
    assert len(kept) == 6  # Carol 3 + Dan 2 + Erin 1
    assert {m["sender"] for m in kept} == {"Carol", "Dan", "Erin"}


def test_filter_since_is_inclusive_and_default_noop():
    kept = filter_since(MSGS, "2026-08-11T09:00:00")
    assert len(kept) == len(MSGS)
    assert filter_since(MSGS, None) == MSGS


def test_fetch_messages_honours_since():
    recent = fetch_messages("demo-chat", since="2026-08-14")
    assert len(recent) == 3
    assert top_contributors(count_by_author(recent)) == ["Dan", "Erin"]


def test_message_time_rejects_bad_input():
    with pytest.raises(ValueError):
        message_time({"sender": "X"})
    with pytest.raises(ValueError):
        message_time({"sender": "X", "ts": "not-a-date"})