from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import analyze_project
from .reporters import render_html_report, render_json_report, render_text_report
from .version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qwerty",
        description="基于 AST 的 Python 代码度量工具：圈复杂度、函数行数、类耦合度",
    )
    parser.add_argument("path", nargs="?", default=".", help="待分析的 Python 文件或目录")
    parser.add_argument(
        "-f",
        "--format",
        choices=("text", "json", "html"),
        default="text",
        help="报告格式，默认 text",
    )
    parser.add_argument("-o", "--output", metavar="FILE", help="报告输出路径")
    parser.add_argument("--top", type=int, default=15, help="热点榜单条数，默认 15")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="GLOB",
        help="按相对路径排除文件，可重复使用，如 --exclude 'tests/*'",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"qwerty {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.top < 1:
        parser.error("--top 必须大于 0")

    try:
        result = analyze_project(args.path, exclude_patterns=tuple(args.exclude))
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if result.summary.parsed_files == 0:
        print(f"未在 {args.path} 找到可分析的 Python 文件", file=sys.stderr)
        return 1

    if args.format == "json":
        content = render_json_report(result)
    elif args.format == "html":
        content = render_html_report(result, top=args.top)
    else:
        content = render_text_report(result, top=args.top)

    if args.output:
        target = Path(args.output).expanduser()
    elif args.format == "html":
        target = Path("qwerty-report.html")
    else:
        target = None

    if target is not None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        print(f"报告已写入 {target.resolve()}")
    else:
        print(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
