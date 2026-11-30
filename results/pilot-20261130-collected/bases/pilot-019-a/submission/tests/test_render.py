from collections import Counter

from weekly_report.render import render, render_card


def test_render_includes_title_and_total():
    out = render("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert "# 研发一组 周报" in out
    assert "消息总数：15" in out
    assert "- #发布 × 3" in out


def test_render_handles_empty_topics():
    out = render("研发一组", 0, [], Counter())
    assert "（本周无标记话题）" in out


def test_render_card_is_feishu_interactive_card():
    card = render_card("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert card["header"]["title"]["content"] == "研发一组 周报"
    body = "\n".join(e["text"]["content"] for e in card["elements"] if "text" in e)
    assert "消息总数：15" in body
    assert "活跃贡献者：Alice, Bob" in body
    assert "- #发布 × 3" in body


def test_render_card_handles_empty_topics_and_contributors():
    card = render_card("研发一组", 0, [], Counter())
    body = "\n".join(e["text"]["content"] for e in card["elements"] if "text" in e)
    assert "活跃贡献者：（无）" in body
    assert "（本周无标记话题）" in body