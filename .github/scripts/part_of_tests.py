"""A pytest plugin that runs one part of the tests, and says how many it collected and ran.

Whole files are dealt out so that each part takes about as long. Every part collects all tests
and comes to the same division by itself.
"""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from statistics import fmean

import pytest

PART = re.compile(r"([1-9]\d*)/([1-9]\d*)")


def deal(tests: Mapping[str, int], seconds_each: Mapping[str, float], parts: int) -> dict[str, int]:
    """Gives every file a part, the longest first and always to the part with the least to do.

    A file without a known time counts as an average one of its folder.
    """
    work = {file: count * _seconds(file, seconds_each) for file, count in tests.items()}
    load = [0.0] * parts
    given = {}
    for file in sorted(work, key=lambda file: (-work[file], file)):
        least = load.index(min(load))
        load[least] += work[file]
        given[file] = least + 1
    return given


def _seconds(file: str, seconds_each: Mapping[str, float]) -> float:
    if file in seconds_each:
        return seconds_each[file]
    folder = PurePosixPath(file).parent
    beside = [each for one, each in seconds_each.items() if PurePosixPath(one).parent == folder]
    known = beside or list(seconds_each.values())
    return fmean(known) if known else 1.0


def file_of(nodeid: str) -> str:
    return nodeid.partition("::")[0]


class PartOfTests:
    def __init__(self, part: int, parts: int, times: Path, report: Path) -> None:
        self.part, self.parts = part, parts
        self.times, self.report = times, report
        self.collected: list[str] = []
        self.ran: set[str] = set()
        self.seconds: Counter[str] = Counter()
        self.tests: Counter[str] = Counter()

    @pytest.hookimpl(trylast=True)
    def pytest_collection_modifyitems(
        self, config: pytest.Config, items: list[pytest.Item]
    ) -> None:
        self.collected = sorted(item.nodeid for item in items)
        tests = Counter(map(file_of, self.collected))
        given = deal(tests, json.loads(self.times.read_text()), self.parts)
        mine: list[pytest.Item] = []
        others: list[pytest.Item] = []
        for item in items:
            (mine if given[file_of(item.nodeid)] == self.part else others).append(item)
        config.hook.pytest_deselected(items=others)
        items[:] = mine

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        file = file_of(report.nodeid)
        self.seconds[file] += report.duration
        if report.when == "call" and (not report.skipped or hasattr(report, "wasxfail")):
            self.ran.add(report.nodeid)
            self.tests[file] += 1

    def pytest_terminal_summary(self, terminalreporter: pytest.TerminalReporter) -> None:
        terminalreporter.section("seconds for each test, by file")
        for file, count in sorted(self.tests.items()):
            terminalreporter.write_line(f"time {self.seconds[file] / count:.3f} {file}")

    def pytest_sessionfinish(self) -> None:
        digest = hashlib.sha256("\n".join(self.collected).encode()).hexdigest()
        found = {
            "part": self.part,
            "parts": self.parts,
            "collected": len(self.collected),
            "digest": digest[:16],
            "ran": len(self.ran),
        }
        self.report.parent.mkdir(parents=True, exist_ok=True)
        self.report.write_text(json.dumps(found))


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("parts")
    group.addoption("--part", metavar="K/N", help="run the K-th of N parts")
    group.addoption("--part-times", metavar="FILE", help="seconds for each test, by file")
    group.addoption("--part-report", metavar="FILE", help="where to write what was run")


def pytest_configure(config: pytest.Config) -> None:
    chosen = PART.fullmatch(config.getoption("--part") or "")
    if chosen is None or int(chosen[1]) > int(chosen[2]):
        raise pytest.UsageError("--part takes K/N, with K from 1 to N")
    times, report = (Path(config.getoption(name)) for name in ("--part-times", "--part-report"))
    config.pluginmanager.register(PartOfTests(int(chosen[1]), int(chosen[2]), times, report))
