from __future__ import annotations

from pathlib import Path

from qwerty import QwertyMetricResult, analyze_project
from qwerty.models import FunctionMetric

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample_project"


def test_result_is_qwerty_metric_result() -> None:
    result = analyze_project(SAMPLE)
    assert isinstance(result, QwertyMetricResult)
    payload = result.to_dict()
    assert payload["summary"]["parsed_files"] == len(result.modules)
    assert set(payload) == {
        "root",
        "generated_at",
        "version",
        "modules",
        "functions",
        "classes",
        "errors",
        "summary",
    }


def test_sample_project_metrics() -> None:
    result = analyze_project(SAMPLE)
    assert result.summary.parsed_files == 4
    assert result.summary.total_functions == len(result.functions)
    assert result.summary.total_classes == len(result.classes)
    assert result.errors == []

    legacy = next(item for item in result.functions if item.name == "legacy_price_calculator")
    assert legacy.cyclomatic >= 20
    assert legacy.severity == "critical"

    assert 0 <= result.summary.health <= 100
    assert sum(result.summary.complexity_distribution.values()) == len(result.functions)
    assert sum(result.summary.severity_distribution.values()) == len(result.functions)


def test_functions_are_sorted_and_located() -> None:
    result = analyze_project(SAMPLE)
    legacy = next(item for item in result.functions if item.name == "legacy_price_calculator")
    assert legacy.file == "inventory/service.py"
    assert legacy.lineno > 0
    assert legacy.location == f"{legacy.file}:{legacy.lineno}"
    assert isinstance(legacy, FunctionMetric)
    assert legacy.logical_lines > 0
    assert legacy.end_lineno >= legacy.lineno


def test_syntax_error_is_reported(tmp_path: Path) -> None:
    (tmp_path / "broken.py").write_text("def run(:\n    pass\n", encoding="utf-8")
    (tmp_path / "ok.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    result = analyze_project(tmp_path)
    assert result.summary.parsed_files == 1
    assert result.summary.total_files == 2
    assert len(result.errors) == 1
    assert result.errors[0].file == "broken.py"


def test_exclude_patterns(tmp_path: Path) -> None:
    result = analyze_project(SAMPLE, exclude_patterns=("inventory/utils.py",))
    assert result.summary.parsed_files == 3
    assert all(module.file != "inventory/utils.py" for module in result.modules)


def test_empty_directory(tmp_path: Path) -> None:
    result = analyze_project(tmp_path)
    assert result.summary.parsed_files == 0
    assert result.summary.total_functions == 0
    assert result.summary.health == 0
