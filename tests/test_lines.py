from __future__ import annotations

import ast
import textwrap

from qwerty.metrics.lines import count_logical_lines, count_sloc, span_lines


def test_count_sloc_ignores_blank_and_comments() -> None:
    source = textwrap.dedent(
        """
        import os

        # 注释不计入
        def run():
            value = 1

            return value
        """
    )
    assert count_sloc(source.splitlines()) == 4


def test_logical_lines_excludes_nested_scope() -> None:
    module = ast.parse(
        textwrap.dedent(
            """
            def outer():
                first = 1
                if first:
                    second = 2
                def inner():
                    return 3
                return first
            """
        )
    )
    outer = module.body[0]
    assert count_logical_lines(outer.body) == 5


def test_span_lines_uses_end_lineno() -> None:
    module = ast.parse("def run():\n    value = 1\n    return value\n")
    node = module.body[0]
    assert span_lines(node) == 3
