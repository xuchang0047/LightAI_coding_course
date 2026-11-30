import json

from dep_audit.classify import (
    classify_all,
    exceeds_threshold,
    needs_manual_review,
    risk_level,
    violations,
)
from dep_audit.report import render_json, render_markdown, report_payload, summarize


def dep(name, license_id, direct=True, version="1.0"):
    return {"name": name, "version": version, "license": license_id, "direct": direct}


MIXED = classify_all(
    [
        dep("mysql-connector-python", "GPL-3.0"),
        dep("ghostscript-py", "AGPL-3.0", direct=False),
        dep("certifi", "MPL-2.0", direct=False),
        dep("requests", "Apache-2.0"),
        dep("fontforge-bindings", "BeiTech-Commercial-1.1"),
        dep("broken", ""),
    ]
)

ABOVE_HIGH = {"broken", "fontforge-bindings", "ghostscript-py", "mysql-connector-python"}


def test_unknown_license_is_not_low_and_needs_review():
    assert risk_level("BeiTech-Commercial-1.1") == "unknown"
    assert needs_manual_review({"license": "BeiTech-Commercial-1.1"})
    entry = next(d for d in MIXED if d["name"] == "fontforge-bindings")
    assert entry["risk"] == "unknown"
    assert entry["manual_review"] is True


def test_unknown_is_never_grouped_as_low_risk():
    md = render_markdown("风控后台", MIXED)
    low_section = md.split("## 低风险")[1].split("## ")[0]
    assert "fontforge-bindings" not in low_section
    assert "## 未知许可证（需人工确认）" in md


def test_summary_counts_reconcile():
    stats = summarize(MIXED)
    assert stats["total"] == 6
    assert stats["high"] == 2
    assert stats["medium"] == 1
    assert stats["low"] == 1
    assert stats["unknown"] == 2  # 未填 + 没见过的
    assert stats["at_risk"] == 5
    assert stats["high"] + stats["medium"] + stats["low"] + stats["unknown"] == stats["total"]
    assert stats["incompatible"] == 2


def test_json_report_lists_incompatible_licenses():
    payload = json.loads(render_json("风控后台", MIXED))
    assert payload["project"] == "风控后台"
    assert payload["summary"]["at_risk"] == 5
    assert payload["incompatible"] == ["ghostscript-py", "mysql-connector-python"]
    by_name = {d["name"]: d for d in payload["dependencies"]}
    assert by_name["ghostscript-py"]["incompatible"] is True
    assert by_name["ghostscript-py"]["scope"] == "transitive"
    assert by_name["requests"]["risk"] == "low"
    assert by_name["fontforge-bindings"]["risk"] == "unknown"


def test_json_payload_matches_markdown_counts():
    md = render_markdown("风控后台", MIXED)
    payload = report_payload("风控后台", MIXED)
    assert f"- 依赖总数：{payload['summary']['total']}" in md
    assert f"- 有风险合计：{payload['summary']['at_risk']}" in md
    assert f"- 许可证不兼容：{payload['summary']['incompatible']}" in md


def test_threshold_comparison():
    assert exceeds_threshold("high", "medium")
    assert exceeds_threshold("medium", "medium")
    assert not exceeds_threshold("low", "medium")
    # 未知许可证按 high 对待，不能被阈值比较放过
    assert exceeds_threshold("unknown", "high")


def test_violations_only_above_threshold():
    assert {d["name"] for d in violations(MIXED, "high")} == ABOVE_HIGH
    assert {d["name"] for d in violations(MIXED, "medium")} == ABOVE_HIGH | {"certifi"}
    assert {d["name"] for d in violations(MIXED, "low")} == ABOVE_HIGH | {
        "certifi",
        "requests",
    }