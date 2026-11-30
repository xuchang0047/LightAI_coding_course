import json

from oncall_digest.aggregate import (ack_latency, busiest_hour, count_by_assignee,
                                     hourly_breakdown, resolve_latency,
                                     severity_breakdown, team_breakdown)
from oncall_digest.load import load_alerts


def test_hourly_breakdown_buckets_by_hour_of_day():
    hours = hourly_breakdown(load_alerts("2026-08-17"))
    assert hours["02"] == 2
    assert sum(hours.values()) == 7


def test_busiest_hour_picks_hour_with_most_alerts():
    assert busiest_hour(load_alerts()) == "02"


def test_busiest_hour_ties_go_to_earlier_hour():
    alerts = [
        {"assignee": "a", "severity": "P1", "fired_at": "2026-08-17T09:00:00"},
        {"assignee": "a", "severity": "P1", "fired_at": "2026-08-17T07:00:00"},
    ]
    assert busiest_hour(alerts) == "07"


def test_busiest_hour_is_none_for_empty_day():
    assert busiest_hour([]) is None


def test_load_alerts_filters_by_team():
    alerts = load_alerts("2026-08-17", team="交易组")
    # 08-17 当天交易组：zhangwei 3 条 + chenhao 1 条 + sunqi 1 条
    assert len(alerts) == 5
    assert all(a["team"] == "交易组" for a in alerts)


def test_load_alerts_combines_day_and_team_filters():
    alerts = load_alerts(team="基础架构组")
    assert {a["team"] for a in alerts} == {"基础架构组"}
    assert len(alerts) == 7


def test_unknown_team_yields_no_alerts():
    assert load_alerts(team="不存在组") == []


def test_aggregates_work_on_single_team_slice():
    alerts = load_alerts(team="交易组")
    assert count_by_assignee(alerts)["chenhao"] == 4
    assert busiest_hour(load_alerts("2026-08-18", team="交易组")) == "02"
    assert sum(severity_breakdown(alerts).values()) == len(alerts)
    assert ack_latency(alerts)["zhangwei"] > 0
    assert resolve_latency(alerts)["chenhao"] > 0
    assert team_breakdown(alerts) == {"交易组": len(alerts)}


def test_cli_markdown_and_wecom_output(capsys):
    from oncall_digest.cli import main

    main(["--day", "2026-08-17", "--team", "交易组"])
    out = capsys.readouterr().out
    assert "# 值班日报 · 2026-08-17 · 交易组" in out
    assert "- 最忙时段：02 点" in out
    assert "liyang" not in out  # liyang 属于基础架构组

    main(["--day", "2026-08-17", "--wecom"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["msgtype"] == "markdown"
    assert "zhangwei" in payload["markdown"]["content"]