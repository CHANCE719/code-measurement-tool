from __future__ import annotations

from .models import Severity

CYCLOMATIC_THRESHOLDS = (5, 10, 20)
FUNCTION_LINE_THRESHOLDS = (20, 50, 100)
COUPLING_THRESHOLDS = (5, 10, 20)

COMPLEXITY_BUCKETS: tuple[tuple[str, int, int | None], ...] = (
    ("1-5", 1, 5),
    ("6-10", 6, 10),
    ("11-20", 11, 20),
    ("21-40", 21, 40),
    ("41+", 41, None),
)

SEVERITY_ORDER: dict[str, int] = {
    "low": 0,
    "moderate": 1,
    "high": 2,
    "critical": 3,
}


def _grade(value: int, thresholds: tuple[int, int, int]) -> Severity:
    low, moderate, high = thresholds
    if value <= low:
        return "low"
    if value <= moderate:
        return "moderate"
    if value <= high:
        return "high"
    return "critical"


def cyclomatic_severity(value: int) -> Severity:
    return _grade(value, CYCLOMATIC_THRESHOLDS)


def function_line_severity(value: int) -> Severity:
    return _grade(value, FUNCTION_LINE_THRESHOLDS)


def coupling_severity(value: int) -> Severity:
    return _grade(value, COUPLING_THRESHOLDS)


def worst_severity(*values: Severity) -> Severity:
    return max(values, key=lambda item: SEVERITY_ORDER[item])


def complexity_bucket(value: int) -> str:
    for label, lower, upper in COMPLEXITY_BUCKETS:
        if value >= lower and (upper is None or value <= upper):
            return label
    return COMPLEXITY_BUCKETS[-1][0]


def module_health(
    sloc: int,
    max_cyclomatic: int,
    average_cyclomatic: float,
    max_function_lines: int,
    max_coupling: int,
) -> int:
    penalty = max(0, max_cyclomatic - 10) * 1.5
    penalty += max(0, average_cyclomatic - 5) * 3
    penalty += max(0, max_function_lines - 50) * 0.2
    penalty += max(0, max_coupling - 10) * 1.0
    penalty += max(0, sloc - 400) * 0.02
    return round(max(0.0, min(100.0, 100.0 - penalty)))
