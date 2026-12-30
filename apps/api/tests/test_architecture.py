import ast
import importlib
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from devdb.sample.consumers import SAMPLE_CONSUMERS

from app.consumers import CONSUMERS
from app.features.payments.domain.terms import PaymentKind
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


TAKES_FROM_A_CARRIER = re.compile(
    r"penalt|deduct|set_?off|clawback|withh[eo]ld_(pay|money|amount)|recover_from|passed_on|charge_(rider|shop"
    r"|carrier|host)",
    re.IGNORECASE,
)
"""Words for taking money from a rider, a shop or their pay."""
WORDS_ONLY = {"features/payments/domain/terms.py", "features/payments/tables.py"}
"""They name the kinds of money and take none."""
TAKES_NOTHING_FROM_THEM = {
    PaymentKind.CARRIAGE: "A seller pays it.",
    PaymentKind.STORAGE_EXTENSION: "A seller or a buyer pays it.",
    PaymentKind.SUBSCRIPTION: "A seller pays it.",
    PaymentKind.SITE_RENT: "By contract, and for no parcel.",
    PaymentKind.REFUND: "It goes back to whoever paid.",
    PaymentKind.COMPENSATION: "A seller gets it from us.",
}
MAY_TAKE_FROM_THEM = {PaymentKind.PENALTY}


def takes_without_asking(source: str) -> list[str]:
    """Names in code that take money from whoever carries, unless the file asks whether an
    objection is open."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        for field in ("name", "id", "attr", "arg"):
            value = getattr(node, field, None)
            if isinstance(value, str):
                names.add(value)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            names.update([node.value] if node.value.isidentifier() else [])
    if "objection_is_open" in names:
        return []
    return sorted(name for name in names if TAKES_FROM_A_CARRIER.search(name))


def test_nothing_takes_money_from_a_carrier_while_an_objection_is_open() -> None:
    """Their page promises it. Whoever adds a deduction, a set-off or a claim that is passed on
    calls `custody.queries.objection_is_open` in the same file, and takes nothing while it says
    yes."""
    offenders = {
        str(path.relative_to(APP)): names
        for path in (*APP.rglob("*.py"), *WORKER.rglob("*.py"))
        if (names := takes_without_asking(path.read_text()))
        and (APP not in path.parents or str(path.relative_to(APP)) not in WORDS_ONLY)
    }
    assert offenders == {}


def test_every_kind_of_money_says_whether_it_takes_from_a_carrier() -> None:
    """A new kind has to be sorted here before it can be used. One that may take from them comes
    with a test that nothing is taken while an objection is open."""
    assert set(PaymentKind) == set(TAKES_NOTHING_FROM_THEM) | MAY_TAKE_FROM_THEM


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("def settle(pay): return pay.less(self.deduction)", ["deduction"]),
        ("PaymentTerms(kind=PaymentKind.PENALTY)", ["PENALTY"]),
        ("LINES = {'set_off': 1}", ["set_off"]),
        ("def charge_rider(parcel): ...", ["charge_rider"]),
        ("def charge_rider(parcel):\n    if objection_is_open(session, parcel): return", []),
        ("def pay(rider): ...", []),
    ],
)
def test_the_search_for_deductions_finds_them(source: str, expected: list[str]) -> None:
    assert takes_without_asking(source) == expected
