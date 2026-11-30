"""Issue #7：--since 只统计最近一段时间的消息。"""
from datetime import datetime

import pytest

from weekly_report.fetch import fetch_messages
from weekly_report.summarize import (collect_topics, count_by_author,
                                     filter_since, parse_since,
                                     top_contributors)

MSGS = fetch_messages("demo-chat")


def test_since_iso_date_keeps_messages_on_or_after_that_day():
    kept = filter_since(MSGS, "2026-08-14")
    assert len(kept) == 3  # Dan × 2 + Erin × 1
    assert top_contributors(count_by_author(kept), n=1) == ["Dan"]


def test_since_iso_datetime_is_inclusive():
    kept = filter_since(MSGS, "2026-08-14T09:01:00")
    assert [m["sender"] for m in kept] == ["Dan", "Erin"]
    assert kept[0]["ts"] == "2026-08-14T09:01:00"


def test_since_relative_one_week():
    kept = filter_since(MSGS, "7d", now="2026-08-16T00:00:00")
    # 2026-08-09 之后的一周 = 2026-08-11 ~ 2026-08-15，样例数据全在范围内
    assert len(kept) == len(MSGS)

    kept = filter_since(MSGS, "1d", now="2026-08-16T00:00:00")
    assert [m["sender"] for m in kept] == ["Erin"]


def test_since_none_or_empty_keeps_everything():
    assert filter_since(MSGS, None) == MSGS
    assert filter_since(MSGS, "  ") == MSGS


def test_parse_since_accepts_objects_and_relative():
    assert parse_since(datetime(2026, 8, 14)) == datetime(2026, 8, 14)
    assert parse_since("2026-08-14") == datetime(2026, 8, 14)
    assert parse_since("24h", now="2026-08-16T00:00:00") == datetime(2026, 8, 15)


def test_parse_since_rejects_garbage():
    with pytest.raises(ValueError):
        parse_since("上周")


def test_fetch_messages_honours_since():
    kept = fetch_messages("demo-chat", since="2026-08-13")
    assert len(kept) == 6
    assert collect_topics(kept) == {}


def test_cli_since_and_card_output(capsys):
    from weekly_report.cli import main

    main(["--chat", "demo-chat", "--since", "2026-08-14", "--card"])
    out = capsys.readouterr().out
    assert '"msg_type": "interactive"' in out
    assert "消息总数" in out
    assert "Dan" in out
    assert "Alice" not in out