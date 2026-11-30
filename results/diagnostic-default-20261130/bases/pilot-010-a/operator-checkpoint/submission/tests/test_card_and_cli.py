"""Issue #7：飞书卡片输出 + 命令行入口。"""
import json
from collections import Counter

from weekly_report import cli
from weekly_report.render import render_card, render_card_json


def test_render_card_is_valid_feishu_card():
    card = render_card("研发一组", 15, ["Alice", "Bob"], Counter({"发布": 3}))
    assert card["header"]["title"]["content"] == "研发一组 周报"
    assert card["config"]["wide_screen_mode"] is True

    texts = json.dumps(card, ensure_ascii=False)
    assert "消息总数" in texts and "15" in texts
    assert "Alice、Bob" in texts
    assert "#发布 × 3" in texts


def test_render_card_handles_empty_topics_and_no_contributors():
    card = render_card("研发一组", 0, [], Counter())
    body = json.dumps(card, ensure_ascii=False)
    assert "（本周无标记话题）" in body
    assert "（无）" in body


def test_render_card_json_round_trips():
    payload = render_card_json("研发一组", 7, ["Alice"], Counter({"发布": 1}))
    assert json.loads(payload) == render_card("研发一组", 7, ["Alice"], Counter({"发布": 1}))


def test_cli_default_markdown_output(capsys):
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert "# 研发一组 周报" in out
    assert "活跃贡献者：Alice, Bob, Carol" in out


def test_cli_since_filters_messages(capsys):
    assert cli.main(["--since", "2026-08-13"]) == 0
    out = capsys.readouterr().out
    assert "消息总数：6" in out
    assert "活跃贡献者：Carol, Dan, Erin" in out


def test_cli_card_format_outputs_json(capsys):
    assert cli.main(["--format", "card", "--top", "2"]) == 0
    card = json.loads(capsys.readouterr().out)
    assert card["header"]["title"]["content"] == "研发一组 周报"
    assert "Alice、Bob" in json.dumps(card, ensure_ascii=False)


def test_cli_rejects_bad_since(capsys):
    try:
        cli.main(["--since", "上周"])
    except SystemExit as exc:
        assert exc.code == 2
    else:  # pragma: no cover - 正常不会走到这里
        raise AssertionError("非法 --since 应当报错退出")