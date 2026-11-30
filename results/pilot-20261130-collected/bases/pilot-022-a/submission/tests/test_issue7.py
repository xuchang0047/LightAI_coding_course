import json

from weekly_report.fetch import fetch_messages, filter_since, resolve_since
from weekly_report.render import render_card, render_card_json
from weekly_report.summarize import top_contributors


def test_default_output_is_feishu_card(capsys):
    from weekly_report.cli import main

    main([])
    out = capsys.readouterr().out
    card = json.loads(out)
    assert card["header"]["title"]["content"] == "研发一组 周报"
    assert "Alice" in json.dumps(card, ensure_ascii=False)


def test_markdown_format_still_available(capsys):
    from weekly_report.cli import main

    main(["--format", "markdown"])
    out = capsys.readouterr().out
    assert out.startswith("# 研发一组 周报")
    assert "消息总数：15" in out


def test_since_relative_keeps_last_week():
    msgs = fetch_messages("demo-chat", since="1d")
    # 最新消息是 2026-08-15T09:00，往前一天只剩 Dan(08-14 09:00) 和 Erin
    assert [m["sender"] for m in msgs] == ["Dan", "Dan", "Erin"]


def test_since_absolute_date():
    msgs = fetch_messages("demo-chat", since="2026-08-13")
    assert {m["sender"] for m in msgs} == {"Carol", "Dan", "Erin"}


def test_since_none_keeps_everything():
    assert len(fetch_messages("demo-chat")) == 15
    assert len(filter_since(fetch_messages("demo-chat"), None)) == 15


def test_resolve_since_w_days():
    msgs = fetch_messages("demo-chat")
    assert str(resolve_since("1w", msgs)) == "2026-08-08 09:00:00"


def test_cli_since_filters_card(capsys):
    from weekly_report.cli import main

    main(["--since", "7d"])
    card = json.loads(capsys.readouterr().out)
    assert "15" in json.dumps(card, ensure_ascii=False)


def test_card_has_topics_and_empty_state():
    from collections import Counter

    card = render_card("群", 3, ["Alice"], Counter({"发布": 2, "评审": 1}))
    text = json.dumps(card, ensure_ascii=False)
    assert "#发布 × 2" in text
    assert "1. #发布" in text

    empty = json.dumps(render_card("群", 0, [], Counter()), ensure_ascii=False)
    assert "（本周无标记话题）" in empty
    assert "活跃贡献者" in empty


def test_card_json_is_valid_and_pretty():
    from collections import Counter

    raw = render_card_json("群", 1, [], Counter())
    assert json.loads(raw)["header"]["template"] == "blue"


def test_top_contributors_n_boundaries():
    from collections import Counter

    counts = Counter({"a": 1, "b": 2, "c": 2})
    assert top_contributors(counts) == ["b", "c", "a"]
    assert top_contributors(counts, n=0) == []
    assert len(top_contributors(counts, n=2)) == 2