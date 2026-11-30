import json
from collections import Counter

from oncall_digest import cli
from oncall_digest.aggregate import busiest_hour
from oncall_digest.format import render_wechat_card
from oncall_digest.load import load_alerts


def test_busiest_hour_is_hour_not_date_on_single_day():
    alerts = load_alerts("2026-08-17")
    assert busiest_hour(alerts) == "02"


def test_busiest_hour_empty():
    assert busiest_hour([]) is None


def test_load_alerts_filters_by_team():
    assert len(load_alerts(team="交易组")) == 12
    assert len(load_alerts(team="基础架构组")) == 7
    assert all(a["team"] == "交易组" for a in load_alerts(team="交易组"))


def test_load_alerts_filters_by_day_and_team():
    alerts = load_alerts("2026-08-17", team="交易组")
    assert len(alerts) == 5
    assert {a["assignee"] for a in alerts} == {"zhangwei", "chenhao", "sunqi"}


def test_render_wechat_card_structure_and_latency():
    card = render_wechat_card(
        "2026-08-17",
        7,
        Counter({"zhangwei": 3, "liyang": 2}),
        {"zhangwei": 45.0},
        "02",
        Counter({"P1": 2}),
        ack_latency={"zhangwei": 12.0},
    )
    assert card["msgtype"] == "markdown"
    content = card["markdown"]["content"]
    assert "值班日报 · 2026-08-17" in content
    assert "告警总数：7" in content
    assert "最忙时段：02 点" in content
    assert "zhangwei × 3，平均 45 分钟，平均响应 12 分钟" in content
    assert "liyang × 2" in content
    assert "P1 × 2" in content


def test_cli_team_and_wechat_output(capsys):
    cli.main(["--day", "2026-08-17", "--team", "交易组", "--format", "wechat"])
    card = json.loads(capsys.readouterr().out)
    assert card["msgtype"] == "markdown"
    content = card["markdown"]["content"]
    assert "交易组" in content
    assert "liyang" not in content
    assert "zhangwei" in content