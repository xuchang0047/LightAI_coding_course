import json

from dep_audit.report import build_json, group_by_risk, render_json, render_markdown

CLASSIFIED = [
    {
        "name": "mysql-connector-python",
        "version": "9.1.0",
        "license": "GPL-3.0",
        "direct": True,
        "risk": "high",
        "manual_review": False,
    },
    {
        "name": "requests",
        "version": "2.32.3",
        "license": "Apache-2.0",
        "direct": True,
        "risk": "low",
        "manual_review": False,
    },
    {
        "name": "certifi",
        "version": "2024.8.30",
        "license": "MPL-2.0",
        "direct": False,
        "risk": "medium",
        "manual_review": True,
    },
]


def test_group_by_risk_buckets_every_dependency():
    groups = group_by_risk(CLASSIFIED)
    assert set(groups) == {"high", "medium", "low"}
    assert groups["high"][0]["name"] == "mysql-connector-python"


def test_render_puts_high_risk_first_and_marks_scope():
    out = render_markdown("风控后台", CLASSIFIED)
    assert "- 依赖总数：3" in out
    assert "- 高风险：1" in out
    assert "- 需人工确认：1" in out
    assert out.index("## 高风险") < out.index("## 需评估") < out.index("## 低风险")
    assert "certifi 2024.8.30 — MPL-2.0（间接依赖）" in out


def test_render_handles_empty_manifest():
    out = render_markdown("风控后台", [])
    assert "- 依赖总数：0" in out
    assert "清单为空" in out


def test_render_markdown_shows_unknown_license_group_and_counts():
    classified = [
        {
            "name": "fontforge-bindings",
            "version": "0.3.1",
            "license": "BeiTech-Commercial-1.1",
            "direct": True,
            "risk": "unknown",
            "manual_review": True,
            "incompatible": False,
        },
        {
            "name": "requests",
            "version": "2.32.3",
            "license": "Apache-2.0",
            "direct": True,
            "risk": "low",
            "manual_review": False,
            "incompatible": False,
        },
    ]
    out = render_markdown("风控后台", classified)
    assert "- 未知许可证：1" in out
    assert "- 高风险：0" in out
    assert "## 未知许可证" in out
    # 未知许可证不能混进低风险一栏
    assert out.index("## 未知许可证") < out.index("## 低风险")
    assert "fontforge-bindings 0.3.1 — BeiTech-Commercial-1.1（直接依赖）" in out


def test_build_json_summary_and_incompatible_list():
    payload = build_json("风控后台", CLASSIFIED)
    assert payload["project"] == "风控后台"
    assert payload["summary"] == {
        "total": 3,
        "by_risk": {"high": 1, "medium": 1, "low": 1},
        "manual_review": 1,
        "incompatible": 1,
    }
    assert [dep["name"] for dep in payload["incompatible"]] == ["mysql-connector-python"]
    assert all(dep["incompatible"] for dep in payload["incompatible"])
    # 每条依赖字段齐全，CI 不用再猜
    fields = {"name", "version", "license", "direct", "scope", "risk", "manual_review", "incompatible"}
    assert all(fields <= set(dep) for dep in payload["dependencies"])


def test_render_json_is_loadable_and_keeps_chinese():
    text = render_json("风控后台", CLASSIFIED)
    payload = json.loads(text)
    assert payload["summary"]["total"] == 3
    assert "风控后台" in text
