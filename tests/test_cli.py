from __future__ import annotations

import json
from pathlib import Path

from qwerty.cli import main

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample_project"


def test_json_output(capsys) -> None:
    code = main([str(SAMPLE), "--format", "json"])
    captured = capsys.readouterr()
    assert code == 0
    payload = json.loads(captured.out)
    assert payload["summary"]["parsed_files"] == 4
    assert payload["functions"]


def test_text_output(capsys) -> None:
    code = main([str(SAMPLE), "--top", "3"])
    captured = capsys.readouterr()
    assert code == 0
    assert "Qwerty Metric Report" in captured.out
    assert "圈复杂度热点 TOP 3" in captured.out
    assert "legacy_price_calculator" in captured.out


def test_html_output(tmp_path: Path) -> None:
    target = tmp_path / "report.html"
    code = main([str(SAMPLE), "--format", "html", "--top", "5", "-o", str(target)])
    assert code == 0
    content = target.read_text(encoding="utf-8")
    assert content.startswith("<!DOCTYPE html>")
    assert "QwertyMetricResult" in content
    assert "圈复杂度热点" in content
    assert "badge-critical" in content


def test_missing_path_returns_error_code(capsys) -> None:
    code = main([str(Path("definitely-missing-path"))])
    captured = capsys.readouterr()
    assert code == 2
    assert "路径不存在" in captured.err


def test_empty_directory_returns_one(tmp_path: Path, capsys) -> None:
    code = main([str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 1
    assert "未在" in captured.err
