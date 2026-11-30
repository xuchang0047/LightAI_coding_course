"""Issue #23 的回归测试：未知许可证、--fail-on、JSON 报告。"""
import json

from dep_audit.classify import classify_all, license_compatibility, risk_level
from dep_audit.cli import main
from dep_audit.report import build_json_report, render_markdown

UNKNOWN_DEP = {
    "name": "fontforge-bindings",
    "version": "0.3.1",
    "license": "BeiTech-Commercial-1.1",
    "direct": True,
}

CLASSIFIED = classify_all(
    [
        UNKNOWN_DEP,
        {"name": "requests", "version": "2.32.3", "license": "Apache-2.0", "direct": True},
        {"name": "mysql", "version": "9.1.0", "license": "GPL-3.0", "direct": True},
        {"name": "certifi", "version": "2024.8.30", "license": "MPL-2.0", "direct": False},
    ]
)


def test_unknown_license_is_not_low_risk_and_needs_review():
    assert risk_level("BeiTech-Commercial-1.1") == "unknown"
    dep = next(d for d in CLASSIFIED if d["name"] == "fontforge-bindings")
    assert dep["risk"] == "unknown"
    assert dep["manual_review"] is True
    assert dep["compatibility"] == "unknown"


def test_missing_license_classified_as_unknown():
    dep = classify_all(
        [{"name": "foo", "version": "1.0", "license": "", "direct": True}]
    )[0]
    assert dep["risk"] == "unknown"
    assert dep["manual_review"] is True


def test_compatibility_flags_copyleft_as_incompatible():
    assert license_compatibility("GPL-3.0") == "incompatible"
    assert license_compatibility("AGPL-3.0") == "incompatible"
    assert license_compatibility("MIT") == "compatible"
    dep = next(d for d in CLASSIFIED if d["name"] == "mysql")
    assert dep["incompatible"] is True


def test_markdown_puts_unknown_under_its_own_section_not_low():
    out = render_markdown("风控后台", CLASSIFIED)
    assert "未知许可证" in out
    low_section = out.split("## 低风险", 1)[1].split("\n## ", 1)[0]
    assert "fontforge-bindings" not in low_section
    unknown_section = out.split("## 未知许可证（需确认）", 1)[1].split("\n## ", 1)[0]
    assert "fontforge-bindings" in unknown_section


def test_json_report_is_machine_readable():
    data = build_json_report("风控后台", CLASSIFIED)
    assert data["project"] == "风控后台"
    assert data["summary"]["total"] == 4
    assert data["summary"]["unknown"] == 1
    assert data["summary"]["high"] == 1
    # “有风险”= 非低风险，未知许可证也算
    assert data["summary"]["risky"] == 3
    assert data["incompatible_dependencies"] == ["mysql"]
    unknown = next(d for d in data["dependencies"] if d["name"] == "fontforge-bindings")
    assert unknown["risk"] == "unknown"
    assert unknown["manual_review"] is True
    json.dumps(data)  # 必须能序列化


def test_cli_fail_on_gates_on_risk(capsys):
    assert main(["--fail-on", "high"]) == 1
    assert main(["--fail-on", "low"]) == 1
    capsys.readouterr()


def test_cli_json_out_writes_file(tmp_path, capsys):
    target = tmp_path / "out" / "report.json"
    code = main(["--format", "json", "--json-out", str(target)])
    capsys.readouterr()
    assert code == 0
    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["summary"]["total"] == 18
    assert data["summary"]["unknown"] == 1
    assert "ghostscript-py" in data["incompatible_dependencies"]