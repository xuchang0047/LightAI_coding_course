import json

import pytest

from dep_audit.cli import main


def test_cli_exit_zero_without_fail_on(capsys):
    assert main(["--project", "风控后台"]) == 0
    assert "依赖总数：18" in capsys.readouterr().out


def test_cli_fail_on_high_exits_nonzero(capsys):
    assert main(["--fail-on", "high"]) == 1
    err = capsys.readouterr().err
    assert "达到阈值" in err
    assert "mysql-connector-python" in err


def test_cli_fail_on_low_exits_nonzero(capsys):
    assert main(["--fail-on", "low"]) == 1
    capsys.readouterr()


def test_cli_writes_json_report(tmp_path, capsys):
    target = tmp_path / "report.json"
    assert main(["--format", "both", "--json-out", str(target)]) == 0
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["summary"]["total"] == 18
    assert payload["summary"]["unknown"] == 1
    assert payload["incompatible"] == [
        "ghostscript-py",
        "minio-console-sdk",
        "mysql-connector-python",
        "pdftotext-bin",
    ]
    assert "fontforge-bindings" in payload["manual_review"]


def test_cli_json_only_prints_json(capsys):
    assert main(["--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["at_risk"] == 8
    assert payload["summary"]["unknown"] == 1


def test_cli_rejects_json_out_with_markdown_format(capsys):
    with pytest.raises(SystemExit):
        main(["--format", "markdown", "--json-out", "x.json"])