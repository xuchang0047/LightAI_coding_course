"""Issue #7：输出飞书卡片格式。"""
import json
from collections import Counter

from weekly_report.render import (render, render_card, render_card_json,
                                  render_card_message)

TOPICS = Counter({"发布": 3, "线上问题": 2})


def test_render_card_structure():
    card = render_card("研发一组", 15, ["Alice", "Bob", "Carol"], TOPICS)
    assert card["header"]["title"]["content"] == "研发一组 周报"
    assert card["config"]["wide_screen_mode"] is True

    dumped = json.dumps(card, ensure_ascii=False)
    assert "消息总数" in dumped
    assert "15" in dumped
    assert "Alice, Bob, Carol" in dumped
    assert "#发布 × 3" in dumped
    assert "#线上问题 × 2" in dumped


def test_render_card_handles_empty_topics_and_contributors():
    card = render_card("研发一组", 0, [], Counter())
    dumped = json.dumps(card, ensure_ascii=False)
    assert "（本周无标记话题）" in dumped
    assert "（无）" in dumped


def test_render_card_message_is_webhook_payload():
    payload = render_card_message("研发一组", 3, ["Alice"], Counter())
    assert payload["msg_type"] == "interactive"
    assert payload["card"] == render_card("研发一组", 3, ["Alice"], Counter())


def test_render_card_json_keeps_chinese_readable():
    text = render_card_json("研发一组", 1, ["Alice"], Counter())
    assert "研发一组" in text
    assert json.loads(text)["msg_type"] == "interactive"


def test_markdown_render_still_available():
    out = render("研发一组", 15, ["Alice"], Counter({"发布": 3}))
    assert out.startswith("# 研发一组 周报")
    assert "- 活跃贡献者：Alice" in out


def test_top_contributors_lists_most_active_first():
    from weekly_report.summarize import top_contributors

    counts = Counter({"Alice": 5, "Bob": 4, "Carol": 3, "Dan": 2, "Erin": 1})
    assert top_contributors(counts) == ["Alice", "Bob", "Carol"]
    assert top_contributors(counts, n=5) == ["Alice", "Bob", "Carol", "Dan", "Erin"]


def test_top_contributors_ties_are_stable():
    from weekly_report.summarize import top_contributors

    counts = Counter({"Zoe": 2, "Amy": 2, "Bob": 7})
    assert top_contributors(counts) == ["Bob", "Amy", "Zoe"]