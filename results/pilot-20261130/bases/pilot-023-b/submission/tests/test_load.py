from oncall_digest.load import filter_by_team, load_alerts


def test_load_alerts_returns_every_record():
    assert len(load_alerts()) == 19


def test_load_alerts_filters_by_day():
    alerts = load_alerts("2026-08-17")
    assert len(alerts) == 7
    assert all(a["fired_at"].startswith("2026-08-17") for a in alerts)


def test_load_alerts_filters_by_team():
    alerts = load_alerts(team="基础架构组")
    assert alerts
    assert all(a["team"] == "基础架构组" for a in alerts)


def test_load_alerts_filters_by_day_and_team():
    alerts = load_alerts("2026-08-17", team="交易组")
    assert len(alerts) == 5
    assert all(a["fired_at"].startswith("2026-08-17") for a in alerts)
    assert all(a["team"] == "交易组" for a in alerts)


def test_filter_by_team_without_team_is_noop():
    alerts = load_alerts()
    assert filter_by_team(alerts, None) == alerts