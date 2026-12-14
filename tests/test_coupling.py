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
