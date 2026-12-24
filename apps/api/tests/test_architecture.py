import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.shared.settings import REPOSITORY_ROOT

APP = REPOSITORY_ROOT / "apps" / "api" / "app"
WORKER = REPOSITORY_ROOT / "apps" / "worker" / "worker"
PUBLIC_FEATURE_MODULES = {"commands", "queries"}


def status_writes(source: str, *, in_domain: bool) -> Iterator[int]:
    """Lines that set a status anywhere but on self inside the domain."""
    for node in ast.walk(ast.parse(source)):
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = [
                item
                for target in node.targets
                for item in (target.elts if isinstance(target, ast.Tuple) else [target])
            ]
        elif isinstance(node, ast.AnnAssign | ast.AugAssign):
            targets = [node.target]
        for target in targets:
            if isinstance(target, ast.Attribute) and target.attr.lstrip("_") == "status":
                own = isinstance(target.value, ast.Name) and target.value.id == "self"
                if not (in_domain and own):
                    yield node.lineno
        if isinstance(node, ast.Call):
            called = getattr(node.func, "attr", getattr(node.func, "id", ""))
            names = {word.arg for word in node.keywords}
            literals = {arg.value for arg in node.args if isinstance(arg, ast.Constant)}
            if (called == "values" and "status" in names) or (
                called in {"setattr", "__setattr__"} and "status" in literals
            ):
                yield node.lineno


def test_architecture_status_writers() -> None:
    offenders = [
        f"{path.relative_to(REPOSITORY_ROOT)}:{line}"
        for root in (APP, WORKER)
        for path in root.rglob("*.py")
        for line in status_writes(path.read_text(), in_domain=path.name == "domain.py")
    ]
    assert offenders == []


@pytest.mark.parametrize(
    ("source", "in_domain"),
    [
        ("note.status = 'archived'", False),
        ("note.status = 'archived'", True),
        ("self.status = 'archived'", False),
        ("note.title, note.status = 'a', 'b'", False),
        ("setattr(note, 'status', 'archived')", False),
        ("update(NoteRow).values(status='archived')", False),
    ],
)
def test_the_status_check_catches_violations(source: str, in_domain: bool) -> None:
    assert list(status_writes(source, in_domain=in_domain)) == [1]


def test_features_use_only_each_others_commands_and_queries() -> None:
    offenders = []
    for path in (APP / "features").rglob("*.py"):
        own = path.relative_to(APP / "features").parts[0]
        for node in ast.walk(ast.parse(path.read_text())):
            for module in imported_modules(node):
                parts = module.split(".")
                if parts[:2] != ["app", "features"] or len(parts) < 3 or parts[2] == own:
                    continue
                if len(parts) < 4 or parts[3] not in PUBLIC_FEATURE_MODULES:
                    offenders.append(f"{path.name}: {module}")
    assert offenders == []


def imported_modules(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.module:
        return [f"{node.module}.{alias.name}" for alias in node.names]
    return []


def test_no_feature_file_is_outside_the_layer_rule() -> None:
    known = {
        "__init__",
        "adapters",
        "commands",
        "domain",
        "policy",
        "ports",
        "queries",
        "router",
        "tables",
        "wiring",
    }
    found = {Path(path).stem for path in (APP / "features").rglob("*.py")}
    assert found <= known
