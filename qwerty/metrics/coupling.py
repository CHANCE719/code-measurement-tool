from __future__ import annotations

import ast
import builtins
from dataclasses import dataclass, field

NON_CLASS_MODULES = frozenset({"typing", "typing_extensions", "__future__"})
BUILTIN_NAMES = frozenset(dir(builtins)) | frozenset(
    {
        "self",
        "cls",
        "super",
        "__name__",
        "__file__",
        "__package__",
        "__doc__",
        "__module__",
        "__qualname__",
        "__class__",
        "__dict__",
    }
)


@dataclass(slots=True)
class ImportContext:
    local_modules: set[str] = field(default_factory=set)
    module_classes: dict[str, set[str]] = field(default_factory=dict)
    imported_symbols: dict[str, dict[str, tuple[str | None, str]]] = field(default_factory=dict)
    module_aliases: dict[str, dict[str, str]] = field(default_factory=dict)


def dotted_name(node: ast.AST) -> str | None:
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if not isinstance(current, ast.Name):
        return None
    parts.append(current.id)
    return ".".join(reversed(parts))


def resolve_name(name: str, module: str, context: ImportContext) -> str | None:
    if name in BUILTIN_NAMES:
        return None
    if name in context.module_classes.get(module, set()):
        return f"{module}.{name}"
    for other_module, class_names in context.module_classes.items():
        if name in class_names:
            return f"{other_module}.{name}"
    symbol = context.imported_symbols.get(module, {}).get(name)
    if symbol is not None:
        source, original = symbol
        if source in NON_CLASS_MODULES:
            return None
        if source in context.local_modules and original in context.module_classes.get(source, set()):
            return f"{source}.{original}"
        if original[:1].isupper():
            return f"{source or ''}.{original}" if source else original
        return None
    return None


def class_references(
    class_node: ast.ClassDef,
    module: str,
    context: ImportContext,
) -> tuple[list[str], list[str]]:
    references: set[str] = set()
    stack: list[ast.AST] = []
    stack.extend(class_node.bases)
    stack.extend(class_node.decorator_list)
    stack.extend(class_node.keywords)
    stack.extend(class_node.body)

    while stack:
        node = stack.pop()
        if isinstance(node, ast.ClassDef):
            continue
        if isinstance(node, ast.Name):
            resolved = resolve_name(node.id, module, context)
            if resolved:
                references.add(resolved)
        elif isinstance(node, ast.Attribute):
            path = dotted_name(node)
            if path and "." in path:
                root, _, _ = path.partition(".")
                source = context.module_aliases.get(module, {}).get(root)
                if source and source not in NON_CLASS_MODULES:
                    last = path.rsplit(".", 1)[-1]
                    if last[:1].isupper():
                        references.add(path)
        stack.extend(ast.iter_child_nodes(node))

    references.discard(f"{module}.{class_node.name}")
    bases = sorted({ast.unparse(base).strip() for base in class_node.bases})
    return sorted(references), bases
