from __future__ import annotations

import unicodedata

from ..models import QwertyMetricResult

SEVERITY_LABELS = {
    "low": "低",
    "moderate": "中",
    "high": "高",
    "critical": "极高",
}

WIDTH = 72


def display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def pad(text: str, width: int, align: str = "left") -> str:
    gap = width - display_width(text)
    if gap <= 0:
        return text
    if align == "right":
        return " " * gap + text
    if align == "center":
        left = gap // 2
        return " " * left + text + " " * (gap - left)
    return text + " " * gap


def render_table(headers: list[str], rows: list[list[str]], aligns: list[str]) -> list[str]:
    widths = [
        max(display_width(str(row[index])) for row in [headers, *rows])
        for index in range(len(headers))
    ]
    lines = [
        "  ".join(pad(header, widths[index], aligns[index]) for index, header in enumerate(headers))
    ]
    lines.append("  ".join("-" * width for width in widths))
    for row in rows:
        lines.append(
            "  ".join(pad(str(cell), widths[index], aligns[index]) for index, cell in enumerate(row))
        )
    return lines


def render_text_report(result: QwertyMetricResult, top: int = 10) -> str:
    lines: list[str] = ["=" * WIDTH, " Qwerty Metric Report  (AST 静态度量)", "=" * WIDTH]
    lines.extend(_summary_lines(result))
    lines.append("-" * WIDTH)
    lines.extend(_distribution_lines(result))
    lines.append("-" * WIDTH)
    lines.extend(_function_lines(result, top))
    lines.append("-" * WIDTH)
    lines.extend(_class_lines(result, top))
    lines.append("-" * WIDTH)
    lines.extend(_module_lines(result))
    lines.extend(_error_lines(result))
    lines.append("=" * WIDTH)
    lines.append(" 指标说明: CC=圈复杂度(判定点+1), CBO=类耦合度(可解析的外部类引用数)")
    lines.append(" 健康分: 由最大/平均复杂度、超长函数、高耦合类与文件规模加权扣分得到")
    lines.append("=" * WIDTH)
    return "\n".join(lines)


def _summary_lines(result: QwertyMetricResult) -> list[str]:
    summary = result.summary
    return [
        f" 目标路径     : {result.root}",
        f" 生成时间     : {result.generated_at}",
        f" 工具版本     : {result.version}",
        f" 扫描文件     : {summary.total_files} 个 (成功 {summary.parsed_files}, 失败 {len(result.errors)})",
        f" 代码规模     : {summary.total_lines:,} 行 / {summary.total_sloc:,} 有效行",
        f" 函数 / 方法  : {summary.total_functions}    类 : {summary.total_classes}",
        f" 平均圈复杂度 : {summary.average_cyclomatic:.2f}    最大 : {summary.max_cyclomatic}",
        f" 平均函数行数 : {summary.average_function_lines:.2f}    最大 : {summary.max_function_lines}",
        f" 平均类耦合度 : {summary.average_coupling:.2f}    最大 : {summary.max_coupling}",
        f" 项目健康分   : {summary.health} / 100",
    ]


def _distribution_lines(result: QwertyMetricResult) -> list[str]:
    distribution = result.summary.complexity_distribution
    peak = max(distribution.values(), default=0) or 1
    lines = [" 圈复杂度分布"]
    for label, count in distribution.items():
        bar = "#" * max(1, round(count / peak * 30)) if count else ""
        lines.append(f"   {label:<6} {count:>5}  {bar}")
    return lines


def _function_lines(result: QwertyMetricResult, top: int) -> list[str]:
    hotspots = sorted(
        result.functions,
        key=lambda item: (item.cyclomatic, item.lines),
        reverse=True,
    )[:top]
    rows = [
        [
            str(index + 1),
            item.qualified_name,
            f"{item.file}:{item.lineno}",
            str(item.cyclomatic),
            str(item.lines),
            SEVERITY_LABELS[item.severity],
        ]
        for index, item in enumerate(hotspots)
    ]
    table = render_table(
        ["#", "函数", "位置", "CC", "行数", "风险"],
        rows,
        ["right", "left", "left", "right", "right", "center"],
    )
    return [f" 圈复杂度热点 TOP {top}", *table]


def _class_lines(result: QwertyMetricResult, top: int) -> list[str]:
    classes = sorted(
        result.classes,
        key=lambda item: (item.coupling, item.lines),
        reverse=True,
    )[:top]
    rows = [
        [
            str(index + 1),
            item.qualified_name,
            f"{item.file}:{item.lineno}",
            str(item.coupling),
            str(item.methods),
            SEVERITY_LABELS[item.severity],
        ]
        for index, item in enumerate(classes)
    ]
    table = render_table(
        ["#", "类", "位置", "CBO", "方法数", "风险"],
        rows,
        ["right", "left", "left", "right", "right", "center"],
    )
    return [f" 类耦合度 TOP {top}", *table]


def _module_lines(result: QwertyMetricResult) -> list[str]:
    rows = [
        [
            module.file,
            f"{module.sloc:,}",
            str(module.functions),
            str(module.classes),
            f"{module.average_cyclomatic:.2f}",
            str(module.max_cyclomatic),
            str(module.max_coupling),
            str(module.health),
        ]
        for module in sorted(result.modules, key=lambda item: item.health)
    ]
    table = render_table(
        ["文件", "SLOC", "函数/方法", "类", "平均CC", "最大CC", "最大CBO", "健康分"],
        rows,
        ["left", "right", "right", "right", "right", "right", "right", "right"],
    )
    return [" 文件质量总览", *table]


def _error_lines(result: QwertyMetricResult) -> list[str]:
    if not result.errors:
        return []
    lines = ["-" * WIDTH, f" 解析失败 ({len(result.errors)})"]
    for error in result.errors:
        lines.append(f"   - {error.file}:{error.lineno} {error.message}")
    return lines
