import json

from oncall_digest.aggregate import (busiest_hour, count_by_assignee,
                                    filter_by_team, severity_breakdown)
from oncall_digest.cli import main
from oncall_digest.format import render_card, render_card_content
from oncall_digest.load import load_alerts


def test_load_alerts_filters_by_team():
    alerts = load_alerts("2026-08-17", team="交易组")
    assert len(alerts) == 5
    assert all(a["team"] == "交易组" for a in alerts)


def test_filter_by_team_keeps_everything_without_team():
    alerts = load_alerts()
    assert filter_by_team(alerts, None) == alerts
    assert filter_by_team(alerts, "") == alerts


def test_busiest_hour_per_team():
    # 交易组 2026-08-17 的小时分布：01,02,02,14,21 -> 02
    assert busiest_hour(load_alerts("2026-08-17", team="交易组")) == "02"
    # 基础架构组 2026-08-17 只有 09 和 10 点各一条，取靠前的一个
    assert busiest_hour(load_alerts("2026-08-17", team="基础架构组")) in {"09", "10"}


def test_card_is_wecom_markdown_payload():
    card = render_card("2026-08-17 · 交易组", 5, count_by_assignee(load_alerts("2026-08-17", "交易组")),
                       {"zhangwei": 48.0}, "02", severity_breakdown(load_alerts("2026-08-17", "交易组")),
                       ack={"zhangwei": 14.0})
    assert card["msgtype"] == "markdown"
    assert "2026-08-17 · 交易组" in card["markdown"]["content"]
    assert json.loads(json.dumps(card))["markdown"]["content"] == card["markdown"]["content"]
    # dict 之外，正文也能直接拿来断言/打印
    assert "zhangwei" in card
    assert "平均响应 14 分钟" in str(card)


def test_card_lists_response_time_for_every_assignee():
    alerts = load_alerts("2026-08-17")
    from oncall_digest.aggregate import ack_latency, resolve_latency
    content = render_card_content("2026-08-17", len(alerts), count_by_assignee(alerts),
                                  resolve_latency(alerts), busiest_hour(alerts),
                                  severity_breakdown(alerts), ack=ack_latency(alerts))
    for name in count_by_assignee(alerts):
        assert name in content
    assert content.count("平均响应") == len(count_by_assignee(alerts))


def test_card_quiet_day():
    card = render_card("2026-08-20", 0, {}, {}, None, {})
    content = card["markdown"]["content"]
    assert "最忙时段：（今日无告警）" in content
    assert content.count("- （今日无告警）") == 2


def test_cli_team_filter_markdown(capsys):
    assert main(["--day", "2026-08-17", "--team", "交易组"]) == 0
    out = capsys.readouterr().out
    assert "2026-08-17 · 交易组" in out
    assert "告警总数：5" in out
    assert "liyang" not in out


def test_cli_team_filter_card(capsys):
    assert main(["--day", "2026-08-17", "--team", "基础架构组", "--format", "card"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["msgtype"] == "markdown"
    assert "liyang" in payload["markdown"]["content"]
    assert "zhangwei" not in payload["markdown"]["content"]


def test_cli_default_output_unchanged(capsys):
    assert main(["--day", "2026-08-17"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# 值班日报 · 2026-08-17")
    # 最忙时段是小时，不是日期
    assert "- 最忙时段：02 点" in out