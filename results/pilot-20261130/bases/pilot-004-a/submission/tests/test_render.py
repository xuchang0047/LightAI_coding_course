import json
from collections import Counter

from weekly_report.render import render, render_card


def test_render_card_has_header_and_summary():
    card = render_card("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert card["header"]["title"]["content"] == "研发一组 周报"
    body = json.dumps(card, ensure_ascii=False)
    assert "消息总数" in body
    assert "15" in body
    assert "Alice, Bob" in body
    assert "#发布 × 3" in body


def test_render_card_handles_empty_topics():
    card = render_card("研发一组", 0, [], Counter())
    body = json.dumps(card, ensure_ascii=False)
    assert "（本周无标记话题）" in body
    assert "（无）" in body


def test_render_card_is_json_serializable():
    card = render_card("x", 1, ["A"], Counter({"话题": 1}))
    assert json.loads(json.dumps(card, ensure_ascii=False))["header"]["template"] == "blue"


def test_markdown_render_still_works_after_refactor():
    out = render("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert "# 研发一组 周报" in out
    assert "- 活跃贡献者：Alice, Bob" in out