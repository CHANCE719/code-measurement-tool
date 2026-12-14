from __future__ import annotations

from pathlib import Path

import pytest

from qwerty.analyzer import analyze_project


@pytest.fixture
def project(tmp_path: Path) -> Path:
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "models.py").write_text(
        "class Alpha:\n    pass\n\n\nclass Beta:\n    pass\n",
        encoding="utf-8",
    )
    (package / "service.py").write_text(
        "\n".join(
            [
                "from __future__ import annotations",
                "",
                "import requests",
                "from typing import Optional",
                "from .models import Alpha, Beta",
                "",
                "",
                "class Consumer(Alpha):",
                "    def run(self, value: Beta) -> Optional[Beta]:",
                "        session = requests.Session()",
                "        session.get('https://example.com')",
                "        try:",
                "            return Beta()",
                "        except ValueError:",
                "            return value",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return tmp_path


def test_class_coupling_resolves_project_and_external_classes(project: Path) -> None:
    result = analyze_project(project)
    consumer = next(item for item in result.classes if item.name == "Consumer")
    assert consumer.coupling == 3
    assert set(consumer.coupled_classes) == {
        "pkg.models.Alpha",
        "pkg.models.Beta",
        "requests.Session",
    }
    assert consumer.base_classes == ["Alpha"]


def test_builtin_and_typing_names_are_not_counted(project: Path) -> None:
    result = analyze_project(project)
    consumer = next(item for item in result.classes if item.name == "Consumer")
    joined = " ".join(consumer.coupled_classes)
    assert "ValueError" not in joined
    assert "Optional" not in joined


def test_module_level_coupling(project: Path) -> None:
    result = analyze_project(project)
    service = next(item for item in result.modules if item.module == "pkg.service")
    assert service.efferent_coupling >= 3
    model = next(item for item in result.modules if item.module == "pkg.models")
    assert model.afferent_coupling == 1
    assert 0.0 <= service.instability <= 1.0


def test_module_attribute_class_is_counted(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "pkg" / "shell.py").write_text(
        "import pathlib\n\n\n"
        "class Shell:\n"
        "    def root(self) -> pathlib.Path:\n"
        "        return pathlib.Path('.')\n",
        encoding="utf-8",
    )
    result = analyze_project(tmp_path)
    shell = next(item for item in result.classes if item.name == "Shell")
    assert shell.coupled_classes == ["pathlib.Path"]


def test_imported_alias_resolves_to_original_class(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "pkg" / "alias.py").write_text(
        "from pathlib import Path as PathAlias\n\n\n"
        "class Shell:\n"
        "    def root(self) -> PathAlias:\n"
        "        return PathAlias('.')\n",
        encoding="utf-8",
    )
    result = analyze_project(tmp_path)
    shell = next(item for item in result.classes if item.name == "Shell")
    assert shell.coupled_classes == ["pathlib.Path"]


def test_two_level_relative_import(tmp_path: Path) -> None:
    package = tmp_path / "pkg"
    (package / "sub").mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "common.py").write_text("class Shared:\n    pass\n", encoding="utf-8")
    (package / "sub" / "__init__.py").write_text("", encoding="utf-8")
    (package / "sub" / "mod.py").write_text(
        "from ..common import Shared\n\n\n"
        "class Uses:\n"
        "    def run(self, value: Shared) -> None:\n"
        "        self.value = value\n",
        encoding="utf-8",
    )
    result = analyze_project(tmp_path)
    uses = next(item for item in result.classes if item.name == "Uses")
    assert uses.coupled_classes == ["pkg.common.Shared"]
