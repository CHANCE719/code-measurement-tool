from __future__ import annotations

from html import escape

from ..models import QwertyMetricResult

SEVERITY_LABELS = {
    "low": "低",
    "moderate": "中",
    "high": "高",
    "critical": "极高",
}

SEVERITY_ORDER = {"low": 0, "moderate": 1, "high": 2, "critical": 3}

BUCKET_COLORS = {
    "1-5": "#2da44e",
    "6-10": "#bf8700",
    "11-20": "#e16f24",
    "21-40": "#cf222e",
    "41+": "#7d1c1c",
}

_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f4f6f8;color:#1b1f24;font-family:"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;font-size:14px;line-height:1.6}
.wrap{max-width:1180px;margin:0 auto;padding:32px 24px 72px}
header.top{display:flex;flex-wrap:wrap;gap:16px;justify-content:space-between;align-items:flex-end;margin-bottom:24px}
h1{font-size:26px;margin:0 0 6px;letter-spacing:.5px}
.sub{color:#5c6773;margin:0;font-size:13px}
.meta{display:flex;flex-wrap:wrap;gap:8px}
.meta span{background:#fff;border:1px solid #e3e6ea;border-radius:999px;padding:5px 12px;font-size:12px;color:#5c6773}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin-bottom:18px}
.kpi{background:#fff;border:1px solid #e3e6ea;border-radius:12px;padding:16px 18px;display:flex;flex-direction:column;gap:2px;box-shadow:0 1px 2px rgba(16,24,40,.04)}
.kpi-label{font-size:12px;color:#5c6773}
.kpi-value{font-size:24px;font-weight:600;letter-spacing:.4px}
.kpi-hint{font-size:11px;color:#8a94a0}
.card{background:#fff;border:1px solid #e3e6ea;border-radius:12px;padding:20px 22px;margin-bottom:18px;box-shadow:0 1px 2px rgba(16,24,40,.04)}
.card h2{font-size:16px;margin:0 0 4px}
.card p.desc{margin:0 0 16px;color:#5c6773;font-size:12.5px}
.grid-2{display:grid;grid-template-columns:1.05fr .95fr;gap:18px}
@media(max-width:900px){.grid-2{grid-template-columns:1fr}}
.chart{width:100%;height:auto;display:block}
.chart-label{font-size:12px;fill:#5c6773}
.chart-value{font-size:12px;fill:#1b1f24}
.table-wrap{overflow-x:auto}
table.data{width:100%;border-collapse:collapse;font-size:12.8px}
table.data th{text-align:left;font-weight:600;color:#5c6773;border-bottom:1px solid #e3e6ea;padding:9px 10px;white-space:nowrap;background:#fafbfc}
table.data th[data-sort]{cursor:pointer;user-select:none}
table.data th[data-sort]:hover{color:#2f6feb}
table.data th[data-dir="desc"]::after{content:" \\2193";color:#2f6feb}
table.data th[data-dir="asc"]::after{content:" \\2191";color:#2f6feb}
table.data td{padding:8px 10px;border-bottom:1px solid #f0f2f4;vertical-align:middle}
table.data tbody tr:hover{background:#f8fafc}
.mono{font-family:"Cascadia Mono",Consolas,"Courier New",monospace;font-size:12px}
.muted{color:#8a94a0}
.badge{display:inline-block;border-radius:999px;padding:2px 9px;font-size:11.5px;font-weight:600;white-space:nowrap}
.badge-low{background:#e8f5ec;color:#1a7f37}
.badge-moderate{background:#fdf3d8;color:#9a6700}
.badge-high{background:#fdeade;color:#bc4c00}
.badge-critical{background:#fde8e8;color:#b42318}
.health{display:flex;align-items:center;gap:8px;min-width:96px}
.health-bar{flex:1;height:6px;border-radius:3px;background:#eef0f3;overflow:hidden}
.health-bar i{display:block;height:100%}
.bars-sev{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
.sev-item{flex:1;min-width:104px;background:#fafbfc;border:1px solid #eef0f3;border-radius:10px;padding:10px 12px}
.sev-item b{display:block;font-size:18px}
.sev-item span{font-size:12px;color:#5c6773}
input.filter{width:100%;max-width:320px;padding:8px 12px;border:1px solid #d8dde3;border-radius:8px;font-size:13px;margin-bottom:12px;outline:none}
input.filter:focus{border-color:#2f6feb;box-shadow:0 0 0 3px rgba(47,111,235,.12)}
.errors{list-style:none;padding:0;margin:0}
.errors li{font-size:12.5px;color:#b42318;padding:4px 0}
.defs{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.defs div{background:#fafbfc;border:1px solid #eef0f3;border-radius:10px;padding:12px 14px}
.defs b{display:block;margin-bottom:2px;font-size:13px}
.defs p{margin:0;font-size:12.5px;color:#5c6773}
footer{color:#8a94a0;font-size:12px;text-align:center;margin-top:26px}
"""

_SCRIPT = """
(function () {
  document.querySelectorAll('table.sortable').forEach(function (table) {
    Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, index) {
      if (!th.dataset.sort) return;
      th.addEventListener('click', function () {
        var tbody = table.tBodies[0];
        var rows = Array.prototype.slice.call(tbody.rows);
        var numeric = th.dataset.type === 'number';
        var ascending = th.dataset.dir !== 'asc';
        Array.prototype.forEach.call(table.tHead.rows[0].cells, function (item) { delete item.dataset.dir; });
        th.dataset.dir = ascending ? 'asc' : 'desc';
        var factor = ascending ? 1 : -1;
        rows.sort(function (a, b) {
          var left = a.cells[index].dataset.value || '';
          var right = b.cells[index].dataset.value || '';
          if (numeric) {
            return (parseFloat(left) - parseFloat(right)) * factor;
          }
          return left.localeCompare(right, 'zh-CN') * factor;
        });
        rows.forEach(function (row) { tbody.appendChild(row); });
      });
    });
  });
  var filter = document.getElementById('function-filter');
  if (filter) {
    filter.addEventListener('input', function () {
      var keyword = this.value.toLowerCase();
      document.querySelectorAll('#functions-body tr').forEach(function (row) {
        row.style.display = row.textContent.toLowerCase().indexOf(keyword) === -1 ? 'none' : '';
      });
    });
  }
})();
"""


def render_html_report(result: QwertyMetricResult, top: int = 20) -> str:
    summary = result.summary
    functions = sorted(
        result.functions,
        key=lambda item: (SEVERITY_ORDER[item.severity], item.cyclomatic, item.lines),
        reverse=True,
    )[:top]
    classes = sorted(result.classes, key=lambda item: (item.coupling, item.lines), reverse=True)[:top]
    modules = sorted(result.modules, key=lambda item: (item.health, -item.sloc))

    body = "".join(
        [
            _header(result),
            _kpis(summary, len(result.errors)),
            '<div class="grid-2">',
            _distribution_section(summary),
            _severity_section(summary),
            "</div>",
            _function_section(functions),
            _module_section(modules),
            _class_section(classes),
            _definition_section(),
            _error_section(result),
            "<footer>由 qwerty-metrics 生成 · 度量结果结构体 QwertyMetricResult</footer>",
            "</div>",
            f"<script>{_SCRIPT}</script>",
            "</body></html>",
        ]
    )
    return "".join(
        [
            "<!DOCTYPE html>",
            '<html lang="zh-CN"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>Qwerty 代码质量报告 - {escape(result.root)}</title>",
            f'<style>{_STYLE}</style></head><body><div class="wrap">',
            body,
        ]
    )


def _header(result: QwertyMetricResult) -> str:
    return "".join(
        [
            '<header class="top"><div>',
            "<h1>Qwerty 代码质量报告</h1>",
            f'<p class="sub">基于 Python AST 的静态度量 · {_risk_sentence(result)}</p>',
            "</div>",
            '<div class="meta">',
            f"<span>目标：{escape(result.root)}</span>",
            f"<span>生成时间：{escape(result.generated_at)}</span>",
            f"<span>版本：{escape(result.version)}</span>",
            "</div></header>",
        ]
    )


def _kpis(summary, error_count: int) -> str:
    cards = "".join(
        [
            _kpi("扫描文件", f"{summary.parsed_files}", f"失败 {error_count}"),
            _kpi("有效代码行", f"{summary.total_sloc:,}", f"总行数 {summary.total_lines:,}"),
            _kpi("函数 / 方法", f"{summary.total_functions}", f"类 {summary.total_classes} 个"),
            _kpi("平均圈复杂度", f"{summary.average_cyclomatic:.2f}", f"峰值 {summary.max_cyclomatic}"),
            _kpi(
                "平均函数行数",
                f"{summary.average_function_lines:.1f}",
                f"峰值 {summary.max_function_lines}",
            ),
            _kpi("平均类耦合度", f"{summary.average_coupling:.2f}", f"峰值 {summary.max_coupling}"),
            _kpi("项目健康分", f"{summary.health}", "满分 100"),
        ]
    )
    return f'<section class="kpis">{cards}</section>'


def _distribution_section(summary) -> str:
    return "".join(
        [
            '<section class="card"><h2>圈复杂度分布</h2>',
            '<p class="desc">按函数/方法统计，括号内为占全部函数的比例。</p>',
            _distribution_chart(summary.complexity_distribution),
            "</section>",
        ]
    )


def _severity_section(summary) -> str:
    cards = "".join(
        _severity_card(label, summary.severity_distribution.get(key, 0))
        for key, label in SEVERITY_LABELS.items()
    )
    return "".join(
        [
            '<section class="card"><h2>风险等级分布</h2>',
            '<p class="desc">风险等级取圈复杂度与函数行数中更严重的一档。</p>',
            f'<div class="bars-sev">{cards}</div>',
            "</section>",
        ]
    )


def _function_section(functions: list) -> str:
    rows = []
    for index, item in enumerate(functions):
        severity = item.severity
        rows.append(
            [
                (f'<span class="muted">{index + 1}</span>', str(index + 1)),
                (f'<span class="mono">{escape(item.qualified_name)}</span>', item.qualified_name),
                (
                    f'<span class="mono muted">{escape(item.file)}:{item.lineno}</span>',
                    f"{item.file}:{item.lineno}",
                ),
                (str(item.cyclomatic), str(item.cyclomatic)),
                (str(item.lines), str(item.lines)),
                (str(item.nesting), str(item.nesting)),
                (str(item.parameters), str(item.parameters)),
                (_badge(severity), str(SEVERITY_ORDER[severity])),
            ]
        )
    table = _table(
        "functions",
        [
            ("#", "number"),
            ("函数 / 方法", "text"),
            ("位置", "text"),
            ("圈复杂度", "number"),
            ("行数", "number"),
            ("嵌套", "number"),
            ("参数", "number"),
            ("风险", "number"),
        ],
        rows,
    )
    return "".join(
        [
            '<section class="card"><h2>圈复杂度热点</h2>',
            f'<p class="desc">按风险等级与圈复杂度排序，展示前 {len(functions)} 个函数，可输入关键字筛选。</p>',
            '<input class="filter" id="function-filter" type="search" placeholder="筛选函数名、文件或风险等级">',
            f'<div class="table-wrap">{table}</div></section>',
        ]
    )


def _module_section(modules: list) -> str:
    rows = []
    for item in modules:
        rows.append(
            [
                (f'<span class="mono">{escape(item.file)}</span>', item.file),
                (f"{item.sloc:,}", str(item.sloc)),
                (str(item.functions), str(item.functions)),
                (str(item.classes), str(item.classes)),
                (f"{item.average_cyclomatic:.2f}", f"{item.average_cyclomatic:.2f}"),
                (str(item.max_cyclomatic), str(item.max_cyclomatic)),
                (f"{item.average_coupling:.2f}", f"{item.average_coupling:.2f}"),
                (str(item.max_coupling), str(item.max_coupling)),
                (str(item.efferent_coupling), str(item.efferent_coupling)),
                (str(item.afferent_coupling), str(item.afferent_coupling)),
                (_health_markup(item.health), str(item.health)),
            ]
        )
    table = _table(
        "modules",
        [
            ("文件", "text"),
            ("SLOC", "number"),
            ("函数/方法", "number"),
            ("类", "number"),
            ("平均 CC", "number"),
            ("最大 CC", "number"),
            ("平均 CBO", "number"),
            ("最大 CBO", "number"),
            ("Ce", "number"),
            ("Ca", "number"),
            ("健康分", "number"),
        ],
        rows,
    )
    return "".join(
        [
            '<section class="card"><h2>文件质量总览</h2>',
            '<p class="desc">按健康分升序排列，Ce / Ca 为模块出度与入度耦合。</p>',
            f'<div class="table-wrap">{table}</div></section>',
        ]
    )


def _class_section(classes: list) -> str:
    rows = []
    for index, item in enumerate(classes):
        coupled = "、".join(item.coupled_classes) if item.coupled_classes else "—"
        if len(coupled) > 48:
            coupled = coupled[:46] + "…"
        rows.append(
            [
                (f'<span class="muted">{index + 1}</span>', str(index + 1)),
                (f'<span class="mono">{escape(item.qualified_name)}</span>', item.qualified_name),
                (
                    f'<span class="mono muted">{escape(item.file)}:{item.lineno}</span>',
                    f"{item.file}:{item.lineno}",
                ),
                (str(item.coupling), str(item.coupling)),
                (str(item.methods), str(item.methods)),
                (str(item.lines), str(item.lines)),
                (f'<span class="muted">{escape(coupled)}</span>', coupled),
                (_badge(item.severity), str(SEVERITY_ORDER[item.severity])),
            ]
        )
    table = _table(
        "classes",
        [
            ("#", "number"),
            ("类", "text"),
            ("位置", "text"),
            ("CBO", "number"),
            ("方法", "number"),
            ("行数", "number"),
            ("耦合对象", "text"),
            ("风险", "number"),
        ],
        rows,
    )
    return "".join(
        [
            '<section class="card"><h2>类耦合度排行</h2>',
            f'<p class="desc">CBO 统计类可解析到的其他类引用数量，展示前 {len(classes)} 个类。</p>',
            f'<div class="table-wrap">{table}</div></section>',
        ]
    )


def _definition_section() -> str:
    defs = "".join(
        [
            _definition(
                "圈复杂度 CC",
                "函数体内判定点数量加 1；if/for/while/except/assert/条件表达式、布尔运算符与 match 分支计入。",
            ),
            _definition("函数行数", "从 def 行到函数体最后一行的物理行数，与主流检查工具的认定一致。"),
            _definition(
                "类耦合度 CBO",
                "类中可解析到的其他类引用去重计数，包含继承、注解与方法调用，排除内置类与 self/cls。",
            ),
            _definition("健康分", "从 100 分开始，按超限复杂度、超长函数、高耦合类与文件规模扣分，最低 0 分。"),
        ]
    )
    return "".join(
        [
            '<section class="card"><h2>指标口径</h2>',
            '<p class="desc">报告中所有数值均由 AST 静态推导，不执行被分析代码。</p>',
            f'<div class="defs">{defs}</div></section>',
        ]
    )


def _error_section(result: QwertyMetricResult) -> str:
    if not result.errors:
        return ""
    items = "".join(
        f"<li>{escape(error.file)}:{error.lineno} — {escape(error.message)}</li>"
        for error in result.errors
    )
    return "".join(
        [
            '<section class="card"><h2>解析失败</h2>',
            '<p class="desc">以下文件未被计入统计，请检查编码或语法。</p>',
            f'<ul class="errors">{items}</ul></section>',
        ]
    )


def _badge(severity: str) -> str:
    return f'<span class="badge badge-{severity}">{SEVERITY_LABELS[severity]}</span>'


def _kpi(label: str, value: str, hint: str) -> str:
    return (
        '<div class="kpi">'
        f'<span class="kpi-label">{escape(label)}</span>'
        f'<span class="kpi-value">{escape(value)}</span>'
        f'<span class="kpi-hint">{escape(hint)}</span>'
        "</div>"
    )


def _severity_card(label: str, count: int) -> str:
    return f'<div class="sev-item"><b>{count}</b><span>{escape(label)}风险函数</span></div>'


def _definition(title: str, text: str) -> str:
    return f"<div><b>{escape(title)}</b><p>{escape(text)}</p></div>"


def _health_markup(score: int) -> str:
    if score >= 80:
        color = "#2da44e"
    elif score >= 60:
        color = "#bf8700"
    else:
        color = "#cf222e"
    return (
        '<div class="health">'
        f'<span class="health-bar"><i style="width:{score}%;background:{color}"></i></span>'
        f"<b>{score}</b>"
        "</div>"
    )


def _distribution_chart(distribution: dict[str, int]) -> str:
    total = sum(distribution.values())
    peak = max(distribution.values(), default=0) or 1
    row_height = 30
    height = row_height * max(1, len(distribution)) + 10
    parts = [
        f'<svg class="chart" viewBox="0 0 680 {height}" '
        'preserveAspectRatio="xMidYMid meet" role="img" aria-label="圈复杂度分布">'
    ]
    for index, (label, count) in enumerate(distribution.items()):
        y = index * row_height + 6
        width = (count / peak) * 430 if count else 0
        share = (count / total * 100) if total else 0
        parts.append(f'<text class="chart-label" x="0" y="{y + 14}">{escape(label)}</text>')
        parts.append(f'<rect x="54" y="{y + 2}" width="430" height="16" rx="4" fill="#eef0f3"/>')
        if width:
            parts.append(
                f'<rect x="54" y="{y + 2}" width="{width:.1f}" height="16" rx="4" '
                f'fill="{BUCKET_COLORS.get(label, "#2f6feb")}"/>'
            )
        parts.append(
            f'<text class="chart-value" x="496" y="{y + 14}">{count} 个 ({share:.1f}%)</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _table(
    table_id: str,
    headers: list[tuple[str, str]],
    rows: list[list[tuple[str, str]]],
) -> str:
    head = "".join(
        f'<th data-sort="1" data-type="{kind}">{escape(title)}</th>' for title, kind in headers
    )
    body = "".join(
        "<tr>"
        + "".join(
            f'<td data-value="{escape(value, quote=True)}">{markup}</td>' for markup, value in row
        )
        + "</tr>"
        for row in rows
    )
    return (
        f'<table class="data sortable" id="{table_id}">'
        f"<thead><tr>{head}</tr></thead>"
        f'<tbody id="{table_id}-body">{body}</tbody></table>'
    )


def _risk_sentence(result: QwertyMetricResult) -> str:
    if not result.functions:
        return "未发现可度量的函数，请确认目标路径包含 Python 源码。"
    worst_function = max(result.functions, key=lambda item: (item.cyclomatic, item.lines))
    parts = [
        f"复杂度最高为 {worst_function.qualified_name}"
        f"（CC={worst_function.cyclomatic}，{worst_function.lines} 行）"
    ]
    if result.classes:
        worst_class = max(result.classes, key=lambda item: item.coupling)
        parts.append(f"耦合最高为 {worst_class.qualified_name}（CBO={worst_class.coupling}）")
    if result.modules:
        weakest = min(result.modules, key=lambda item: item.health)
        parts.append(f"健康分最低文件为 {weakest.file}（{weakest.health} 分）")
    return "；".join(parts)
