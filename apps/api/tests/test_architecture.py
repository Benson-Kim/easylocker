import ast
import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from devdb.sample.consumers import SAMPLE_CONSUMERS

from app.consumers import CONSUMERS
from app.shared.ports import Topic
from app.shared.settings import REPOSITORY_ROOT

APP = REPOSITORY_ROOT / "apps" / "api" / "app"
WORKER = REPOSITORY_ROOT / "apps" / "worker" / "worker"
SAMPLE = REPOSITORY_ROOT / "apps" / "api" / "devdb" / "sample"
PUBLIC_FEATURE_MODULES = {"commands", "events", "queries", "wiring"}


def is_domain(path: Path) -> bool:
    """A feature's domain is domain.py, or a package called domain."""
    return path.name == "domain.py" or path.parent.name == "domain"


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
        for root in (APP, WORKER, SAMPLE)
        for path in root.rglob("*.py")
        for line in status_writes(path.read_text(), in_domain=is_domain(path))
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
        "consumers",
        "domain",
        "events",
        "fakes",
        "policy",
        "ports",
        "queries",
        "router",
        "tables",
        "wiring",
    }
    features = [folder for folder in (APP / "features").iterdir() if folder.is_dir()]
    found = {
        path.relative_to(folder).parts[0].removesuffix(".py")
        for folder in (*features, SAMPLE)
        for path in folder.rglob("*.py")
    }
    assert found <= known


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("parcels/domain.py", True),
        ("parcels/domain/parcel.py", True),
        ("parcels/commands.py", False),
        ("parcels/fakes.py", False),
    ],
)
def test_a_domain_may_be_a_module_or_a_package(path: str, expected: bool) -> None:
    assert is_domain(Path(path)) is expected


def test_running_code_uses_no_fakes() -> None:
    offenders = [
        path.name
        for path in running_code()
        if path.stem != "fakes"
        for node in ast.walk(ast.parse(path.read_text()))
        if any("fakes" in module.split(".") for module in imported_modules(node))
    ]
    assert offenders == []


def declared_topics(package: str) -> set[Topic]:
    events = importlib.import_module(f"{package}.events")
    return {value for value in vars(events).values() if isinstance(value, Topic)}


def test_every_declared_topic_has_a_consumer() -> None:
    features = [path.parent.name for path in (APP / "features").glob("*/events.py")]
    for name in features:
        for topic in declared_topics(f"app.features.{name}"):
            assert CONSUMERS.for_topic(topic.name), topic.name
    sample = declared_topics("devdb.sample")
    assert len(sample) == 3
    assert all(SAMPLE_CONSUMERS.for_topic(topic.name) for topic in sample)


MIGRATION_HELPERS = APP / "shared" / "table_access.py"
SETTINGS = APP / "shared" / "settings.py"
CLOCK = APP / "shared" / "clock.py"
CLOCK_READS = {("datetime", "now"), ("datetime", "utcnow"), ("datetime", "today")}
CLOCK_READS |= {("date", "today"), ("time", "time")}


def reaches_migrations(source: str) -> bool:
    """Whether running code could migrate, or see the owner's connection."""
    for node in ast.walk(ast.parse(source)):
        modules = imported_modules(node)
        if any(name.split(".")[0] == "alembic" or "table_access" in name for name in modules):
            return True
        if any(name.endswith(".MigrationSettings") for name in modules):
            return True
        named = getattr(node, "attr", getattr(node, "id", None))
        if named == "MigrationSettings":
            return True
        if isinstance(node, ast.Constant) and node.value in {"alembic", "alembic.command"}:
            return True
    return False


def clock_reads(source: str) -> list[int]:
    return [
        node.lineno
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Attribute)
        and (getattr(node.value, "attr", getattr(node.value, "id", "")), node.attr) in CLOCK_READS
    ]


def running_code() -> list[Path]:
    return [path for root in (APP, WORKER) for path in root.rglob("*.py")]


def test_running_code_cannot_migrate() -> None:
    offenders = [
        path.name
        for path in running_code()
        if path not in {MIGRATION_HELPERS, SETTINGS} and reaches_migrations(path.read_text())
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "source",
    [
        "import alembic.command",
        "from alembic import command",
        "from alembic.command import upgrade",
        "def start():\n    from alembic import command as c",
        "importlib.import_module('alembic.command')",
        "from app.shared.settings import MigrationSettings",
        "settings.MigrationSettings()",
    ],
)
def test_the_migration_check_catches_violations(source: str) -> None:
    assert reaches_migrations(source)


def test_only_the_clock_reads_the_time() -> None:
    offenders = [
        f"{path.name}:{line}"
        for path in (*running_code(), *SAMPLE.rglob("*.py"))
        if path != CLOCK
        for line in clock_reads(path.read_text())
    ]
    assert offenders == []
    assert clock_reads(CLOCK.read_text())


def calls_in(path: Path) -> Iterator[tuple[str, ast.Call]]:
    """Every call, with the function it is written in."""
    for function in ast.walk(ast.parse(path.read_text())):
        if isinstance(function, ast.FunctionDef):
            for node in ast.walk(function):
                if isinstance(node, ast.Call):
                    yield function.name, node


def named(node: ast.expr) -> str:
    return str(getattr(node, "attr", getattr(node, "id", "")))


def test_a_parcel_is_loaded_and_saved_in_one_place_that_asks_about_holds() -> None:
    """Whoever else made a Parcel or wrote its row would move one that people stopped."""
    parcels = APP / "features" / "parcels"
    loads, writes = set(), set()
    for path in running_code():
        source = path.read_text()
        makes = "app.features.parcels.domain.parcel import" in source
        for function, call in calls_in(path):
            if makes and named(call.func) == "Parcel":
                loads.add((path, function, len(call.args)))
            about = {named(argument) for argument in call.args}
            if (
                named(call.func) in {"update", "insert", "update_versioned"}
                and "ParcelRow" in about
            ):
                writes.add(path)
    assert loads == {(parcels / "adapters.py", "get_owned", 2)}
    assert writes <= {parcels / "adapters.py"}


def test_whoever_sends_a_code_asks_about_holds() -> None:
    """`_send_once` is called only for a need that is told now, which none is during a hold. Before
    you add another sender here, let it call require_no_hold."""
    senders = {
        function
        for path in (APP / "features" / "access_grants" / "commands").glob("*.py")
        for function, call in calls_in(path)
        if named(call.func) == "send_code"
    }
    assert senders == {"_send_once", "_send_again", "send_again"}
    asking = {
        name
        for file in ("sending.py", "asking_again.py")
        for name, call in calls_in(APP / "features" / "access_grants" / "commands" / file)
        if named(call.func) == "require_no_hold"
    }
    assert asking == {"_send_again", "replace", "send_again"}
