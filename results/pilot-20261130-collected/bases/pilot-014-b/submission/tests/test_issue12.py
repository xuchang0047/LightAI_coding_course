import json
from collections import Counter

from oncall_digest.aggregate import ack_latency, busiest_hour, count_by_assignee
from oncall_digest.format import render_wechat_card
from oncall_digest.load import load_alerts


def test_load_alerts_filters_by_team():
    alerts = load_alerts(team="交易组")
    assert len(alerts) == 12
    assert all(a["team"] == "交易组" for a in alerts)


def test_load_alerts_filters_by_day_and_team():
    alerts = load_alerts("2026-08-17", team="基础架构组")
    assert len(alerts) == 2
    assert all(a["team"] == "基础架构组" for a in alerts)


def test_load_alerts_without_team_keeps_everything():
    assert len(load_alerts(team=None)) == 19


def test_busiest_hour_ignores_date_after_team_filter():
    assert busiest_hour(load_alerts(team="基础架构组")) == "10"


def test_render_wechat_card_is_robot_payload_with_response_time():
    alerts = load_alerts("2026-08-17")
    payload = json.loads(render_wechat_card(
        "2026-08-17",
        len(alerts),
        count_by_assignee(alerts),
        ack_latency(alerts),
        busiest_hour(alerts),
        Counter(a["severity"] for a in alerts),
    ))
    assert payload["msgtype"] == "markdown"
    content = payload["markdown"]["content"]
    assert "值班日报" in content
    assert "最忙时段：02 点" in content
    # 每个人的响应时间要出现在卡片里
    assert "zhangwei × 3，平均响应 9 分钟" in content


def test_render_wechat_card_handles_quiet_day():
    payload = json.loads(render_wechat_card("2026-08-20", 0, Counter(), {}, None, Counter()))
    content = payload["markdown"]["content"]
    assert "最忙时段：（今日无告警）" in content
    assert content.count("（今日无告警）") == 3