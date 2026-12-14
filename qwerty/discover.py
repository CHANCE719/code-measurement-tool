from __future__ import annotations

import os
from fnmatch import fnmatch
from pathlib import Path
from typing import Iterable

DEFAULT_EXCLUDED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".idea",
        ".vscode",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "build",
        "dist",
        "node_modules",
        "site-packages",
        ".eggs",
    }
)


def resolve_root(root: str | Path) -> Path:
    path = Path(root).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"路径不存在: {path}")
    return path


def discover_python_files(
    root: Path,
    excluded_dirs: Iterable[str] = DEFAULT_EXCLUDED_DIRS,
    exclude_patterns: Iterable[str] = (),
) -> list[Path]:
    patterns = tuple(exclude_patterns)
    excluded = set(excluded_dirs)

    if root.is_file():
        return [root] if root.suffix == ".py" else []

    found: list[Path] = []
    for current, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name for name in dirnames if name not in excluded and not name.startswith(".")
        )
        for filename in sorted(filenames):
            if not filename.endswith(".py"):
                continue
            path = Path(current) / filename
            relative = path.relative_to(root).as_posix()
            if any(fnmatch(relative, pattern) for pattern in patterns):
                continue
            found.append(path)
    return found


def module_name_for(path: Path, root: Path) -> str:
    if root.is_file() or path == root:
        return path.stem if path.stem != "__init__" else path.parent.name
    relative = path.relative_to(root)
    parts = list(relative.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts) if parts else root.name
