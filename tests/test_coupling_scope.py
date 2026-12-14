from __future__ import annotations

from pathlib import Path

from qwerty.analyzer import analyze_project


def build(tmp_path: Path, files: dict[str, str]) -> Path:
    for relative, content in files.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return tmp_path


def test_self_reference_is_not_counted(tmp_path: Path) -> None:
    project = build(
        tmp_path,
        {
            "pkg/__init__.py": "",
            "pkg/tree.py": (
                "class Node:\n"
                "    def link(self, other: Node) -> None:\n"
                "        self.parent = other\n"
            ),
        },
    )
    result = analyze_project(project)
    node = next(item for item in result.classes if item.name == "Node")
    assert node.coupling == 0


def test_nested_class_is_measured_independently(tmp_path: Path) -> None:
    project = build(
        tmp_path,
        {
            "pkg/__init__.py": "",
            "pkg/scope.py": (
                "class Hidden:\n"
                "    pass\n"
                "\n"
                "\n"
                "class Outer:\n"
                "    class Inner:\n"
                "        def build(self) -> Outer:\n"
                "            return Outer()\n"
                "\n"
                "        def hide(self) -> Hidden:\n"
                "            return Hidden()\n"
                "\n"
                "    def make(self) -> Inner:\n"
                "        return self.Inner()\n"
            ),
        },
    )
    result = analyze_project(project)
    outer = next(item for item in result.classes if item.name == "Outer")
    inner = next(item for item in result.classes if item.name == "Inner")
    assert outer.coupling == 1
    assert inner.coupling == 2


def test_typing_generics_do_not_couple(tmp_path: Path) -> None:
    project = build(
        tmp_path,
        {
            "pkg/__init__.py": "",
            "pkg/store.py": (
                "from typing import Dict, List, Optional\n"
                "\n"
                "\n"
                "class Store:\n"
                "    def put(self, payload: Dict[str, List[int]]) -> Optional[int]:\n"
                "        return None\n"
            ),
        },
    )
    result = analyze_project(project)
    store = next(item for item in result.classes if item.name == "Store")
    assert store.coupling == 0


def test_lambda_and_comprehension_references_count(tmp_path: Path) -> None:
    project = build(
        tmp_path,
        {
            "pkg/__init__.py": "",
            "pkg/models.py": "class Row:\n    pass\n",
            "pkg/loader.py": (
                "from .models import Row\n"
                "\n"
                "\n"
                "class Loader:\n"
                "    def build(self, rows):\n"
                "        mapper = lambda value: Row()\n"
                "        return [mapper(row) for row in rows if row]\n"
            ),
        },
    )
    result = analyze_project(project)
    loader = next(item for item in result.classes if item.name == "Loader")
    assert loader.coupling == 1
    assert loader.coupled_classes == ["pkg.models.Row"]
