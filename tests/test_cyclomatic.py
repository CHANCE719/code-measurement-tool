from __future__ import annotations

import ast
import textwrap

from qwerty.metrics.cyclomatic import complexity_of, count_parameters, max_nesting


def parse_function(code: str) -> ast.FunctionDef:
    module = ast.parse(textwrap.dedent(code))
    node = module.body[0]
    assert isinstance(node, ast.FunctionDef)
    return node


def test_straight_line_function_is_one() -> None:
    node = parse_function(
        """
        def plain(value):
            total = value + 1
            return total
        """
    )
    assert complexity_of(node.body) == 1


def test_if_elif_counts_each_branch() -> None:
    node = parse_function(
        """
        def branch(value):
            if value > 10:
                return "big"
            elif value > 5:
                return "middle"
            else:
                return "small"
        """
    )
    assert complexity_of(node.body) == 3


def test_boolean_operators_add_paths() -> None:
    node = parse_function(
        """
        def guard(a, b, c):
            if a and b or c:
                return True
            return False
        """
    )
    assert complexity_of(node.body) == 4


def test_loops_and_exceptions_and_assert() -> None:
    node = parse_function(
        """
        def loop(items):
            total = 0
            for item in items:
                while item > 0:
                    item -= 1
            assert total >= 0
            try:
                total += 1
            except ValueError:
                total = 0
            except TypeError:
                total = -1
            return total
        """
    )
    assert complexity_of(node.body) == 6


def test_comprehension_conditions() -> None:
    node = parse_function(
        """
        def pick(values):
            return [value for value in values if value > 0 if value < 10]
        """
    )
    assert complexity_of(node.body) == 3


def test_conditional_expression() -> None:
    node = parse_function(
        """
        def choose(flag, left, right):
            return left if flag else right
        """
    )
    assert complexity_of(node.body) == 2


def test_match_statement_cases() -> None:
    node = parse_function(
        """
        def route(command):
            match command:
                case "start":
                    return 1
                case "stop":
                    return 2
            return 0
        """
    )
    assert complexity_of(node.body) == 3


def test_nested_function_is_measured_separately() -> None:
    node = parse_function(
        """
        def outer(value):
            def inner(flag):
                if flag:
                    return 1
                return 0
            return inner(value > 0) if value else inner(False)
        """
    )
    assert complexity_of(node.body) == 2
    inner = node.body[0]
    assert isinstance(inner, ast.FunctionDef)
    assert complexity_of(inner.body) == 2


def test_parameter_count_includes_varargs() -> None:
    node = parse_function(
        """
        def handler(first, second=1, *args, third, **kwargs):
            return first
        """
    )
    assert count_parameters(node) == 5


def test_max_nesting() -> None:
    node = parse_function(
        """
        def deep(data):
            for row in data:
                if row:
                    with open(row) as handle:
                        for line in handle:
                            return line
            return None
        """
    )
    assert max_nesting(node.body) == 4
