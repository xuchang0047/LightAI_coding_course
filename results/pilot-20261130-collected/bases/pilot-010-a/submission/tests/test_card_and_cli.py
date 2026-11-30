import json
from collections import Counter

from weekly_report.cli import resolve_since
from weekly_report.render import render, render_card, render_card_json


def test_top_contributors_handles_ties_stably():
    from weekly_report.summarize import top_contributors

    counts = Counter({"Zoe": 3, "Amy": 3, "Bob": 1})
    assert top_contributors(counts) == ["Amy", "Zoe", "Bob"]


def test_render_markdown_shows_since_range():
    out = render("研发一组", 6, ["Carol"], Counter(), since="7d")
    assert "统计范围：7d 之后" in out
    assert "（本周无标记话题）" in out


def test_render_card_is_feishu_interactive_card():
    card = render_card("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert card["header"]["title"]["content"] == "研发一组 周报"
    body = "\n".join(e["text"]["content"] for e in card["elements"] if "text" in e)
    assert "消息总数：15" in body
    assert "Alice, Bob" in body
    assert "#发布 × 3" in body


def test_render_card_json_round_trips():
    payload = json.loads(render_card_json("研发一组", 0, [], Counter()))
    assert payload["header"]["template"] == "blue"


def test_resolve_since_relative_and_iso():
    now = __import__("datetime").datetime(2026, 8, 15, 12, 0, 0)
    assert resolve_since("7d", now=now).isoformat() == "2026-08-08T12:00:00"
    assert resolve_since("12h", now=now).isoformat() == "2026-08-15T00:00:00"
    assert resolve_since("2w", now=now).isoformat() == "2026-08-01T12:00:00"
    assert resolve_since("2026-08-13").isoformat() == "2026-08-13T00:00:00"
    assert resolve_since(None) is None


def test_cli_end_to_end_markdown(capsys):
    from weekly_report.cli import main

    main(["--chat", "demo-chat", "--since", "2026-08-13"])
    out = capsys.readouterr().out
    assert "消息总数：6" in out
    assert "活跃贡献者：Carol, Dan, Erin" in out


def test_cli_end_to_end_card(capsys):
    from weekly_report.cli import main

    main(["--chat", "demo-chat", "--format", "card"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["header"]["title"]["content"] == "研发一组 周报"
    body = "\n".join(e["text"]["content"] for e in payload["elements"] if "text" in e)
    assert "活跃贡献者：Alice, Bob, Carol" in body