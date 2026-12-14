from __future__ import annotations

import ast
from collections.abc import Iterable, Iterator

DECISION_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.Assert,
    ast.IfExp,
)

NESTING_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
    ast.Match,
)

SCOPE_NODES = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.ClassDef,
    ast.Lambda,
)


def walk_expressions(nodes: Iterable[ast.AST]) -> Iterator[ast.AST]:
    stack = list(nodes)
    while stack:
        node = stack.pop()
        if isinstance(node, SCOPE_NODES):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def complexity_of(nodes: Iterable[ast.AST]) -> int:
    score = 1
    for node in walk_expressions(nodes):
        if isinstance(node, DECISION_NODES):
            score += 1
        elif isinstance(node, ast.BoolOp):
            score += len(node.values) - 1
        elif isinstance(node, ast.Match):
            score += len(node.cases)
        elif isinstance(node, ast.comprehension):
            score += len(node.ifs)
    return score


def max_nesting(nodes: Iterable[ast.AST]) -> int:
    deepest = 0
    stack = [(node, 0) for node in nodes]
    while stack:
        node, depth = stack.pop()
        if isinstance(node, SCOPE_NODES):
            continue
        current = depth + 1 if isinstance(node, NESTING_NODES) else depth
        deepest = max(deepest, current)
        for child in ast.iter_child_nodes(node):
            stack.append((child, current))
    return deepest


def count_parameters(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    arguments = node.args
    total = len(arguments.posonlyargs) + len(arguments.args) + len(arguments.kwonlyargs)
    if arguments.vararg:
        total += 1
    if arguments.kwarg:
        total += 1
    return total
