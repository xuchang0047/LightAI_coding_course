import json
from collections import Counter

from weekly_report.render import build_card, render, render_card


def test_render_includes_title_and_total():
    out = render("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert "# 研发一组 周报" in out
    assert "消息总数：15" in out
    assert "- #发布 × 3" in out


def test_render_handles_empty_topics():
    out = render("研发一组", 0, [], Counter())
    assert "（本周无标记话题）" in out


def test_render_shows_since_when_given():
    out = render("研发一组", 3, ["Dan"], Counter(), since="2026-08-14")
    assert "统计区间：2026-08-14 之后" in out
    assert "统计区间" not in render("研发一组", 3, ["Dan"], Counter())


def test_build_card_structure():
    card = build_card("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert card["msg_type"] == "interactive"
    assert card["card"]["header"]["title"]["content"] == "研发一组 周报"
    body = json.dumps(card, ensure_ascii=False)
    assert "消息总数：15" in body
    assert "活跃贡献者：Alice, Bob" in body
    assert "#发布 × 3" in body


def test_build_card_handles_empty_inputs():
    card = build_card("空群", 0, [], Counter())
    body = json.dumps(card, ensure_ascii=False)
    assert "活跃贡献者：（无）" in body
    assert "（本周无标记话题）" in body


def test_render_card_returns_chinese_json():
    out = render_card("研发一组", 1, ["Alice"], Counter({"发布": 1}), since="7d")
    data = json.loads(out)
    assert data["msg_type"] == "interactive"
    assert "研发一组 周报" in out  # 中文未被转义
    assert "统计区间：7d 之后" in out