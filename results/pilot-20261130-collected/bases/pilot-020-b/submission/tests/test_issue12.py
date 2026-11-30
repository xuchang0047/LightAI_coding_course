import json

from oncall_digest.aggregate import busiest_hour, filter_by_team
from oncall_digest.format import render_wecom_card
from oncall_digest.load import load_alerts


def test_load_alerts_filters_by_team():
    alerts = load_alerts(team="交易组")
    assert alerts
    assert all(a["team"] == "交易组" for a in alerts)


def test_load_alerts_filters_by_day_and_team():
    alerts = load_alerts("2026-08-17", team="交易组")
    assert len(alerts) == 5
    assert all(a["fired_at"].startswith("2026-08-17") for a in alerts)
    assert all(a["team"] == "交易组" for a in alerts)


def test_load_alerts_without_team_keeps_everyone():
    assert len(load_alerts()) == len(load_alerts(team=None))


def test_filter_by_team_is_noop_when_team_is_empty():
    alerts = load_alerts()
    assert filter_by_team(alerts, None) == alerts


def test_busiest_hour_is_two_digit_hour():
    assert busiest_hour(load_alerts("2026-08-17")) == "02"
    assert busiest_hour([]) is None


def test_render_wecom_card_is_markdown_payload_with_response_times():
    payload = json.loads(render_wecom_card(
        "2026-08-17",
        7,
        {"zhangwei": 3, "liyang": 2},
        {"zhangwei": 58.0, "liyang": 42.0},
        "02",
        {"P1": 2},
        ack={"zhangwei": 12.0, "liyang": 10.0},
        team="交易组",
    ))
    assert payload["msgtype"] == "markdown"
    content = payload["markdown"]["content"]
    assert "值班日报 · 2026-08-17" in content
    assert "统计范围：交易组" in content
    assert "最忙时段：**02 点**" in content
    assert "zhangwei × 3，平均认领 12 分钟，平均关闭 58 分钟" in content
    assert "P1 × 2" in content


def test_render_wecom_card_handles_quiet_day():
    payload = json.loads(render_wecom_card("2026-08-20", 0, {}, {}, None, {}))
    content = payload["markdown"]["content"]
    assert "最忙时段：（今日无告警）" in content
    assert content.count("- （今日无告警）") == 2