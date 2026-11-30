import json

import pytest

from weekly_report.fetch import fetch_messages, filter_since, resolve_since
from weekly_report.render import build_card, render_card
from collections import Counter

from weekly_report.summarize import count_by_author, top_contributors

MSGS = fetch_messages("demo-chat")


def test_top_contributors_picks_most_active():
    # Issue #7：发言最多的 Alice 必须出现在名单里，且排在第一
    assert top_contributors(count_by_author(MSGS))[0] == "Alice"
    assert top_contributors(count_by_author(MSGS)) == ["Alice", "Bob", "Carol"]


def test_top_contributors_ties_are_stable():
    assert top_contributors({"B": 2, "A": 2, "C": 1}) == ["A", "B", "C"]


def test_since_relative_week_keeps_only_last_seven_days():
    # 最新消息 2026-08-15T09:00 往前 7 天 = 2026-08-08T09:00，全部保留
    assert len(fetch_messages("demo-chat", since="7d")) == len(MSGS)
    # 往前 3 天 → 只剩 Bob/Carol/Dan/Erin 之后的消息
    recent = fetch_messages("demo-chat", since="3d")
    assert recent and all(m["ts"] >= "2026-08-12T09:00:00" for m in recent)
    assert {m["sender"] for m in recent} == {"Bob", "Carol", "Dan", "Erin"}


def test_since_accepts_iso_date():
    assert resolve_since("2026-08-13", None).isoformat() == "2026-08-13T00:00:00"
    recent = fetch_messages("demo-chat", since="2026-08-13")
    assert {m["sender"] for m in recent} == {"Carol", "Dan", "Erin"}


def test_since_none_keeps_everything():
    assert filter_since(MSGS, None) == MSGS


def test_since_rejects_garbage():
    with pytest.raises(ValueError):
        resolve_since("上周", None)


def test_render_card_is_valid_feishu_card():
    card = build_card("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert card["header"]["title"]["content"] == "研发一组 周报"
    assert card["config"]["wide_screen_mode"] is True
    json.loads(render_card("研发一组", 15, ["Alice"], {}))


def test_cli_card_output(capsys):
    from weekly_report.cli import main

    main(["--chat", "demo-chat", "--format", "card"])
    payload = json.loads(capsys.readouterr().out)
    body = payload["elements"][0]["text"]["content"]
    assert "Alice" in body and "消息总数" in body