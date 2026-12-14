from __future__ import annotations

import ast
from collections.abc import Iterable, Sequence


def count_sloc(lines: Sequence[str]) -> int:
    return sum(1 for line in lines if line.strip() and not line.strip().startswith("#"))


def count_logical_lines(nodes: Iterable[ast.AST]) -> int:
    total = 0
    stack = list(nodes)
    while stack:
        node = stack.pop()
        if isinstance(node, ast.stmt):
            total += 1
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        stack.extend(ast.iter_child_nodes(node))
    return total


def span_lines(node: ast.AST) -> int:
    start = getattr(node, "lineno", 1)
    end = getattr(node, "end_lineno", start) or start
    return max(1, end - start + 1)
