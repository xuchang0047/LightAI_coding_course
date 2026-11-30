import json

import pytest

from oncall_digest.cli import main
from oncall_digest.aggregate import filter_by_team
from oncall_digest.load import load_alerts


def test_filter_by_team_keeps_only_that_team():
    alerts = filter_by_team(load_alerts(), "交易组")
    assert alerts
    assert all(a["team"] == "交易组" for a in alerts)


def test_filter_by_team_none_is_noop():
    assert filter_by_team(load_alerts(), None) == load_alerts()


def test_load_alerts_filters_by_team():
    alerts = load_alerts(team="基础架构组")
    assert {a["team"] for a in alerts} == {"基础架构组"}


def test_load_alerts_filters_by_day_and_team():
    alerts = load_alerts("2026-08-17", team="交易组")
    assert len(alerts) == 5
    assert all(a["fired_at"].startswith("2026-08-17") for a in alerts)
    assert all(a["team"] == "交易组" for a in alerts)


def test_cli_team_only_reports_that_team(capsys):
    main(["--day", "2026-08-17", "--team", "基础架构组"])
    out = capsys.readouterr().out
    assert "liyang" in out
    assert "zhangwei" not in out
    assert "最忙时段：09 点" in out


def test_cli_wecom_output_is_json(capsys):
    main(["--day", "2026-08-17", "--format", "wecom"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["msgtype"] == "markdown"
    assert "平均响应" in payload["markdown"]["content"]


def test_cli_markdown_is_still_default(capsys):
    main(["--day", "2026-08-17"])
    out = capsys.readouterr().out
    assert out.startswith("# 值班日报 · 2026-08-17")


def test_cli_rejects_unknown_format():
    with pytest.raises(SystemExit):
        main(["--format", "slack"])