from __future__ import annotations

import ast
import tokenize
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .version import __version__
from .discover import (
    DEFAULT_EXCLUDED_DIRS,
    discover_python_files,
    module_name_for,
    resolve_root,
)
from .metrics.coupling import ImportContext, class_references
from .metrics.cyclomatic import complexity_of, count_parameters, max_nesting
from .metrics.lines import count_logical_lines, count_sloc, span_lines
from .models import (
    ClassMetric,
    FunctionMetric,
    ModuleMetric,
    ParseError,
    ProjectSummary,
    QwertyMetricResult,
)
from .rules import (
    COMPLEXITY_BUCKETS,
    complexity_bucket,
    coupling_severity,
    cyclomatic_severity,
    function_line_severity,
    module_health,
    worst_severity,
)


@dataclass(slots=True)
class _ParsedModule:
    path: Path
    module: str
    source: str
    tree: ast.Module


@dataclass(slots=True)
class _ImportScan:
    symbols: dict[str, tuple[str | None, str]]
    aliases: dict[str, str]
    dependencies: set[str]
    statements: int


def analyze_project(
    root: str | Path,
    *,
    exclude_patterns: tuple[str, ...] = (),
    excluded_dirs: frozenset[str] = DEFAULT_EXCLUDED_DIRS,
) -> QwertyMetricResult:
    root_path = resolve_root(root)
    files = discover_python_files(root_path, excluded_dirs, exclude_patterns)
    parsed_modules, errors = _parse_files(files, root_path)
    scans = {
        parsed.module: _scan_imports(parsed.tree, parsed.module, parsed.path.name == "__init__.py")
        for parsed in parsed_modules
    }
    context = _build_import_context(parsed_modules, scans)

    function_metrics: list[FunctionMetric] = []
    class_metrics: list[ClassMetric] = []
    module_metrics: list[ModuleMetric] = []
    module_sloc: dict[str, int] = {}
    module_dependencies: dict[str, set[str]] = {}

    for parsed in parsed_modules:
        metric, functions, classes = _analyze_module(parsed, scans, context, root_path)
        module_metrics.append(metric)
        function_metrics.extend(functions)
        class_metrics.extend(classes)
        module_sloc[metric.module] = metric.sloc
        module_dependencies[metric.module] = scans[metric.module].dependencies

    afferent_counts = _afferent_coupling(module_dependencies)
    module_metrics = [
        _replace_afferent(metric, afferent_counts.get(metric.module, 0)) for metric in module_metrics
    ]
    module_metrics.sort(key=lambda item: item.file)

    summary = _build_summary(module_metrics, function_metrics, class_metrics, errors, module_sloc)

    return QwertyMetricResult(
        root=str(root_path),
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        version=__version__,
        modules=module_metrics,
        functions=function_metrics,
        classes=class_metrics,
        errors=errors,
        summary=summary,
    )


def _parse_files(files: list[Path], root: Path) -> tuple[list[_ParsedModule], list[ParseError]]:
    parsed: list[_ParsedModule] = []
    errors: list[ParseError] = []
    for path in files:
        relative = _display_path(path, root)
        try:
            with tokenize.open(path) as handle:
                source = handle.read()
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            errors.append(ParseError(file=relative, lineno=0, message=f"读取失败: {exc}"))
            continue
        try:
            tree = ast.parse(source, filename=str(path))
        except SyntaxError as exc:
            errors.append(
                ParseError(
                    file=relative,
                    lineno=exc.lineno or 0,
                    message=exc.msg or "语法错误",
                )
            )
            continue
        parsed.append(
            _ParsedModule(
                path=path,
                module=module_name_for(path, root),
                source=source,
                tree=tree,
            )
        )
    return parsed, errors


def _display_path(path: Path, root: Path) -> str:
    try:
        if root.is_file():
            return path.name
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _scan_imports(tree: ast.Module, module: str, is_package: bool) -> _ImportScan:
    symbols: dict[str, tuple[str | None, str]] = {}
    aliases: dict[str, str] = {}
    dependencies: set[str] = set()
    statements = 0

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            statements += 1
            for alias in node.names:
                dependencies.add(alias.name)
                bound = alias.asname or alias.name.split(".")[0]
                aliases[bound] = alias.name if alias.asname else alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom):
            statements += 1
            source = _absolute_module(module, is_package, node.level, node.module)
            if source:
                dependencies.add(source)
            for alias in node.names:
                if alias.name == "*":
                    continue
                bound = alias.asname or alias.name
                symbols[bound] = (source, alias.name)
    return _ImportScan(
        symbols=symbols,
        aliases=aliases,
        dependencies=dependencies,
        statements=statements,
    )


def _absolute_module(module: str, is_package: bool, level: int, target: str | None) -> str | None:
    if level == 0:
        return target
    package = module if is_package else module.rpartition(".")[0]
    parts = package.split(".") if package else []
    trim = level - 1
    if trim > 0:
        parts = parts[:-trim] if trim <= len(parts) else []
    base = ".".join(parts)
    if target:
        return f"{base}.{target}" if base else target
    return base or None


def _build_import_context(
    parsed_modules: list[_ParsedModule],
    scans: dict[str, _ImportScan],
) -> ImportContext:
    context = ImportContext()
    context.local_modules = {item.module for item in parsed_modules}
    for parsed in parsed_modules:
        context.module_classes.setdefault(parsed.module, set())

    for parsed in parsed_modules:
        scan = scans[parsed.module]
        context.imported_symbols[parsed.module] = scan.symbols
        context.module_aliases[parsed.module] = scan.aliases
        for node in ast.walk(parsed.tree):
            if isinstance(node, ast.ClassDef):
                context.module_classes[parsed.module].add(node.name)
    return context


def _analyze_module(
    parsed: _ParsedModule,
    scans: dict[str, _ImportScan],
    context: ImportContext,
    root_path: Path,
) -> tuple[ModuleMetric, list[FunctionMetric], list[ClassMetric]]:
    source_lines = parsed.source.splitlines()
    relative = _display_path(parsed.path, root_path)
    functions: list[FunctionMetric] = []
    classes: list[ClassMetric] = []
    _collect_definitions(parsed.tree, "", parsed.module, relative, context, functions, classes)
    imports = scans[parsed.module]
    metric = _build_module_metric(
        module=parsed.module,
        relative=relative,
        total_lines=len(source_lines),
        sloc=count_sloc(source_lines),
        imports=imports.statements,
        dependencies=imports.dependencies,
        functions=functions,
        classes=classes,
        afferent=0,
    )
    return metric, functions, classes


def _collect_definitions(
    node: ast.AST,
    prefix: str,
    module: str,
    relative: str,
    context: ImportContext,
    functions: list[FunctionMetric],
    classes: list[ClassMetric],
) -> None:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualified = f"{prefix}{child.name}"
            functions.append(_function_metric(child, qualified, module, relative))
            _collect_definitions(child, f"{qualified}.", module, relative, context, functions, classes)
        elif isinstance(child, ast.ClassDef):
            qualified = f"{prefix}{child.name}"
            classes.append(_class_metric(child, qualified, module, relative, context))
            _collect_definitions(child, f"{qualified}.", module, relative, context, functions, classes)
        else:
            _collect_definitions(child, prefix, module, relative, context, functions, classes)


def _function_metric(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    qualified: str,
    module: str,
    relative: str,
) -> FunctionMetric:
    cyclomatic = complexity_of(node.body)
    line_count = span_lines(node)
    return FunctionMetric(
        name=node.name,
        qualified_name=qualified,
        module=module,
        file=relative,
        lineno=node.lineno,
        end_lineno=node.end_lineno or node.lineno,
        parameters=count_parameters(node),
        lines=line_count,
        logical_lines=count_logical_lines(node.body),
        nesting=max_nesting(node.body),
        cyclomatic=cyclomatic,
        severity=worst_severity(cyclomatic_severity(cyclomatic), function_line_severity(line_count)),
    )


def _class_metric(
    node: ast.ClassDef,
    qualified: str,
    module: str,
    relative: str,
    context: ImportContext,
) -> ClassMetric:
    references, bases = class_references(node, module, context)
    methods = sum(
        1 for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    return ClassMetric(
        name=node.name,
        qualified_name=qualified,
        module=module,
        file=relative,
        lineno=node.lineno,
        end_lineno=node.end_lineno or node.lineno,
        methods=methods,
        lines=span_lines(node),
        coupling=len(references),
        coupled_classes=references,
        base_classes=bases,
        severity=coupling_severity(len(references)),
    )


def _build_module_metric(
    module: str,
    relative: str,
    total_lines: int,
    sloc: int,
    imports: int,
    dependencies: set[str],
    functions: list[FunctionMetric],
    classes: list[ClassMetric],
    afferent: int,
) -> ModuleMetric:
    average_cyclomatic = (
        round(sum(item.cyclomatic for item in functions) / len(functions), 2) if functions else 0.0
    )
    max_cyclomatic = max((item.cyclomatic for item in functions), default=0)
    average_function_lines = (
        round(sum(item.lines for item in functions) / len(functions), 2) if functions else 0.0
    )
    max_function_lines = max((item.lines for item in functions), default=0)
    average_coupling = (
        round(sum(item.coupling for item in classes) / len(classes), 2) if classes else 0.0
    )
    max_coupling = max((item.coupling for item in classes), default=0)
    efferent = len(dependencies)
    total_coupling = efferent + afferent
    instability = round(efferent / total_coupling, 2) if total_coupling else 0.0

    return ModuleMetric(
        module=module,
        file=relative,
        lines=total_lines,
        sloc=sloc,
        functions=len(functions),
        classes=len(classes),
        imports=imports,
        efferent_coupling=efferent,
        afferent_coupling=afferent,
        instability=instability,
        average_cyclomatic=average_cyclomatic,
        max_cyclomatic=max_cyclomatic,
        average_function_lines=average_function_lines,
        max_function_lines=max_function_lines,
        average_coupling=average_coupling,
        max_coupling=max_coupling,
        health=module_health(sloc, max_cyclomatic, average_cyclomatic, max_function_lines, max_coupling),
    )


def _replace_afferent(metric: ModuleMetric, afferent: int) -> ModuleMetric:
    total = metric.efferent_coupling + afferent
    metric.afferent_coupling = afferent
    metric.instability = round(metric.efferent_coupling / total, 2) if total else 0.0
    return metric


def _afferent_coupling(dependencies: dict[str, set[str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for module, deps in dependencies.items():
        for dependency in deps:
            if dependency in dependencies and dependency != module:
                counts[dependency] = counts.get(dependency, 0) + 1
    return counts


def _build_summary(
    modules: list[ModuleMetric],
    functions: list[FunctionMetric],
    classes: list[ClassMetric],
    errors: list[ParseError],
    module_sloc: dict[str, int],
) -> ProjectSummary:
    distribution = {label: 0 for label, _, _ in COMPLEXITY_BUCKETS}
    for item in functions:
        distribution[complexity_bucket(item.cyclomatic)] += 1

    severity_distribution = {"low": 0, "moderate": 0, "high": 0, "critical": 0}
    for item in functions:
        severity_distribution[item.severity] += 1

    total_sloc = sum(module_sloc.values())
    weighted_health = 0.0
    if total_sloc:
        for module in modules:
            weight = module_sloc.get(module.module, 0)
            weighted_health += module.health * weight
        weighted_health /= total_sloc
    if not modules:
        weighted_health = 0.0

    return ProjectSummary(
        total_files=len(modules) + len(errors),
        parsed_files=len(modules),
        total_lines=sum(item.lines for item in modules),
        total_sloc=total_sloc,
        total_functions=len(functions),
        total_classes=len(classes),
        average_cyclomatic=_mean(item.cyclomatic for item in functions),
        max_cyclomatic=max((item.cyclomatic for item in functions), default=0),
        average_function_lines=_mean(item.lines for item in functions),
        max_function_lines=max((item.lines for item in functions), default=0),
        average_coupling=_mean(item.coupling for item in classes),
        max_coupling=max((item.coupling for item in classes), default=0),
        health=round(weighted_health),
        complexity_distribution=distribution,
        severity_distribution=severity_distribution,
    )


def _mean(values) -> float:
    collected = list(values)
    if not collected:
        return 0.0
    return round(sum(collected) / len(collected), 2)
