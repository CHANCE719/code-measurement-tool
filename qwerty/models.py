from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

Severity = Literal["low", "moderate", "high", "critical"]


@dataclass(slots=True)
class FunctionMetric:
    name: str
    qualified_name: str
    module: str
    file: str
    lineno: int
    end_lineno: int
    parameters: int
    lines: int
    logical_lines: int
    nesting: int
    cyclomatic: int
    severity: Severity

    @property
    def location(self) -> str:
        return f"{self.file}:{self.lineno}"


@dataclass(slots=True)
class ClassMetric:
    name: str
    qualified_name: str
    module: str
    file: str
    lineno: int
    end_lineno: int
    methods: int
    lines: int
    coupling: int
    coupled_classes: list[str]
    base_classes: list[str]
    severity: Severity


@dataclass(slots=True)
class ModuleMetric:
    module: str
    file: str
    lines: int
    sloc: int
    functions: int
    classes: int
    imports: int
    efferent_coupling: int
    afferent_coupling: int
    instability: float
    average_cyclomatic: float
    max_cyclomatic: int
    average_function_lines: float
    max_function_lines: int
    average_coupling: float
    max_coupling: int
    health: int


@dataclass(slots=True)
class ParseError:
    file: str
    lineno: int
    message: str


@dataclass(slots=True)
class ProjectSummary:
    total_files: int
    parsed_files: int
    total_lines: int
    total_sloc: int
    total_functions: int
    total_classes: int
    average_cyclomatic: float
    max_cyclomatic: int
    average_function_lines: float
    max_function_lines: int
    average_coupling: float
    max_coupling: int
    health: int
    complexity_distribution: dict[str, int]
    severity_distribution: dict[str, int]


@dataclass(slots=True)
class QwertyMetricResult:
    root: str
    generated_at: str
    version: str
    modules: list[ModuleMetric]
    functions: list[FunctionMetric]
    classes: list[ClassMetric]
    errors: list[ParseError]
    summary: ProjectSummary

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
