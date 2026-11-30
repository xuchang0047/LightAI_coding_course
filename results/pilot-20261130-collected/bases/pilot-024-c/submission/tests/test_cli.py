import json

import pytest

from dep_audit.cli import main


def write_manifest(tmp_path, deps):
    import json as _json

    path = tmp_path / "deps.json"
    path.write_text(_json.dumps(deps), encoding="utf-8")
    return str(path)


CLEAN = [
    {"name": "requests", "version": "2.32.3", "license": "Apache-2.0", "direct": True},
    {"name": "urllib3", "version": "2.2.3", "license": "MIT", "direct": False},
]
DIRTY = [
    {"name": "mysql-connector-python", "version": "9.1.0", "license": "GPL-3.0", "direct": True},
]
UNKNOWN = [
    {"name": "fontforge-bindings", "version": "0.3.1", "license": "BeiTech-Commercial-1.1", "direct": True},
]


def test_default_run_prints_markdown_and_exits_zero(tmp_path, capsys):
    manifest = write_manifest(tmp_path, CLEAN)
    assert main(["--manifest", manifest]) == 0
    assert "# " in capsys.readouterr().out


def test_fail_on_clean_manifest_exits_zero(tmp_path, capsys):
    manifest = write_manifest(tmp_path, CLEAN)
    # 全是低风险，--fail-on medium 不该触发
    assert main(["--manifest", manifest, "--fail-on", "medium"]) == 0
    capsys.readouterr()
    # --fail-on low 是"有依赖（低风险及以上）就失败"，这里确实该失败
    assert main(["--manifest", manifest, "--fail-on", "low"]) == 1
    capsys.readouterr()


def test_fail_on_empty_manifest_exits_zero(tmp_path, capsys):
    manifest = write_manifest(tmp_path, [])
    assert main(["--manifest", manifest, "--fail-on", "low"]) == 0
    capsys.readouterr()


@pytest.mark.parametrize("level", ["low", "medium", "high"])
def test_fail_on_triggers_when_high_risk_present(tmp_path, capsys, level):
    manifest = write_manifest(tmp_path, DIRTY)
    assert main(["--manifest", manifest, "--fail-on", level]) == 1
    capsys.readouterr()


def test_fail_on_high_does_not_trigger_for_medium_only(tmp_path, capsys):
    manifest = write_manifest(
        tmp_path, [{"name": "certifi", "version": "1", "license": "MPL-2.0", "direct": False}]
    )
    assert main(["--manifest", manifest, "--fail-on", "high"]) == 0
    capsys.readouterr()


def test_fail_on_high_triggers_for_unknown_license(tmp_path, capsys):
    # 未知许可证没法排除风险，按最高等级处理，CI 上也应该卡住。
    manifest = write_manifest(tmp_path, UNKNOWN)
    assert main(["--manifest", manifest, "--fail-on", "high"]) == 1
    capsys.readouterr()
    assert main(["--manifest", manifest, "--fail-on", "unknown"]) == 1
    capsys.readouterr()


def test_json_format_is_machine_readable(tmp_path, capsys):
    manifest = write_manifest(tmp_path, DIRTY + UNKNOWN)
    assert main(["--manifest", manifest, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["total"] == 2
    assert payload["summary"]["by_risk"]["unknown"] == 1
    assert {dep["name"] for dep in payload["incompatible"]} == {"mysql-connector-python"}


def test_output_writes_file(tmp_path, capsys):
    manifest = write_manifest(tmp_path, CLEAN)
    out = tmp_path / "report.json"
    assert main(["--manifest", manifest, "--format", "json", "--output", str(out)]) == 0
    assert capsys.readouterr().out == ""
    assert json.loads(out.read_text(encoding="utf-8"))["summary"]["total"] == 2


def test_no_include_transitive_keeps_only_direct(tmp_path, capsys):
    manifest = write_manifest(tmp_path, CLEAN)
    assert main(["--manifest", manifest, "--format", "json", "--no-include-transitive"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [dep["name"] for dep in payload["dependencies"]] == ["requests"]