import json
from collections import Counter

from weekly_report.render import build_card, render, render_card, render_card_json

TOPICS = Counter({"发布": 3, "线上问题": 2})


def _all_text(card):
    parts = []
    for el in card["card"]["elements"]:
        text = el.get("text")
        if text:
            parts.append(text["content"])
    return "\n".join(parts)


def test_build_card_shape():
    card = build_card("研发一组", 15, ["Alice", "Bob", "Carol"], TOPICS)
    assert card["msg_type"] == "interactive"
    assert card["card"]["header"]["title"]["content"] == "研发一组 周报"
    assert card["card"]["elements"]


def test_build_card_contains_stats():
    card = build_card("研发一组", 15, ["Alice", "Bob", "Carol"], TOPICS)
    body = _all_text(card)
    assert "消息总数" in body and "15" in body
    assert "Alice, Bob, Carol" in body
    assert "#发布 × 3" in body


def test_build_card_handles_empty_topics():
    card = build_card("研发一组", 0, [], Counter())
    body = _all_text(card)
    assert "（无）" in body
    assert "（本周无标记话题）" in body


def test_render_card_is_alias_of_build_card():
    assert render_card("x", 1, ["A"], Counter({"t": 1})) == build_card(
        "x", 1, ["A"], Counter({"t": 1})
    )


def test_render_card_json_is_valid_json():
    payload = json.loads(render_card_json("研发一组", 15, ["Alice"], TOPICS, indent=2))
    assert payload["msg_type"] == "interactive"


def test_render_markdown_still_available():
    out = render("研发一组", 15, ["Alice", "Bob", "Carol"], TOPICS)
    assert "# 研发一组 周报" in out
    assert "Alice, Bob, Carol" in out