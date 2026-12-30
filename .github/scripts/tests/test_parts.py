import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from check_parts import faults
from guard_support import REPOSITORY, SCRIPTS
from part_of_tests import deal
from read_test_times import read

FILES = {
    "test_long.py": 3,
    "test_short.py": 2,
    "test_new.py": 4,
}


@pytest.fixture
def run_part(tmp_path: Path):
    for name, count in FILES.items():
        body = f"import pytest\n@pytest.mark.parametrize('n', range({count}))\n"
        (tmp_path / name).write_text(f"{body}def test_it(n): pass\n")
    times = tmp_path / "times.json"
    times.write_text('{"test_long.py": 2.0, "test_short.py": 0.1}')

    def run(part: str, report: str = "report.json") -> "subprocess.CompletedProcess[str]":
        chosen = ["--part", part, "--part-times", times, "--part-report", tmp_path / report]
        return subprocess.run(  # noqa: S603
            [sys.executable, "-m", "pytest", "-p", "part_of_tests", *chosen, tmp_path],
            cwd=tmp_path,
            env={**os.environ, "PYTHONPATH": os.pathsep.join([str(SCRIPTS), *sys.path])},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    return run


def needs(parts: list[dict], collected: int, result: str = "success") -> dict:
    return {
        "code": {"result": "success", "outputs": {"collected": str(collected)}},
        "tests": {
            "result": result,
            "outputs": {f"part_{part['part']}": json.dumps(part) for part in parts},
        },
    }


def part(number: int, ran: int, **other) -> dict:
    whole = {"part": number, "parts": 2, "collected": 9, "digest": "a", "ran": ran}
    return whole | other


def test_the_parts_take_about_as_long_and_a_new_file_counts_as_an_average_one() -> None:
    given = deal({"a": 10, "b": 5, "c": 5, "new": 4}, {"a": 1.0, "b": 1.0, "c": 1.0}, 2)
    assert given == {"a": 1, "b": 2, "c": 2, "new": 1}
    assert deal({"a": 1, "b": 1}, {}, 2) == {"a": 1, "b": 2}


def test_a_new_file_takes_as_long_as_those_beside_it() -> None:
    known = {"slow/a.py": 3.0, "slow/b.py": 3.0, "quick/c.py": 0.1}
    given = deal({"slow/new.py": 2, "quick/c.py": 10, "quick/new.py": 10}, known, 2)
    assert given == {"slow/new.py": 1, "quick/c.py": 2, "quick/new.py": 2}


def test_every_test_runs_in_one_part(run_part, tmp_path: Path) -> None:
    done = [run_part(f"{number}/2", f"{number}.json") for number in (1, 2)]
    assert [run.returncode for run in done] == [0, 0]
    reports = [json.loads((tmp_path / f"{number}.json").read_text()) for number in (1, 2)]
    assert faults(needs(reports, sum(FILES.values()))) == []
    assert read("".join(run.stdout for run in done)).keys() == FILES.keys()


def test_a_skipped_test_did_not_run(run_part, tmp_path: Path) -> None:
    (tmp_path / "test_skips.py").write_text("import pytest\ndef test_it(): pytest.skip()\n")
    assert run_part("1/1").returncode == 0
    report = json.loads((tmp_path / "report.json").read_text())
    assert (report["collected"], report["ran"]) == (10, 9)


@pytest.mark.parametrize("chosen", ["0/2", "3/2", "1", "1/0", ""])
def test_a_part_that_does_not_exist_is_refused(run_part, chosen: str) -> None:
    done = run_part(chosen)
    assert done.returncode == pytest.ExitCode.USAGE_ERROR
    assert "--part takes K/N" in done.stderr


@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped"])
def test_a_job_that_did_not_pass_fails_the_check(result: str) -> None:
    assert faults(needs([part(1, 4), part(2, 5)], 9, result)) == [f"tests ended with {result}"]


@pytest.mark.parametrize(
    ("parts", "collected", "expected"),
    [
        ([part(1, 4), part(2, 4)], 9, "9 tests were collected and 8 ran"),
        ([part(1, 9)], 9, "1 of 2 parts reported"),
        ([part(1, 4), part(2, 5, digest="b")], 9, "did not collect the same"),
        ([part(1, 4), part(2, 5)], 10, "part 1 collected 9 tests, not 10"),
        ([], 9, "no number of tests"),
        ([part(1, 4), part(2, 5)], 0, "no number of tests"),
    ],
)
def test_a_test_that_nobody_ran_fails_the_check(parts, collected, expected) -> None:
    assert expected in "\n".join(faults(needs(parts, collected)))


def test_the_workflow_hands_every_part_to_the_check() -> None:
    jobs = yaml.safe_load((REPOSITORY / ".github/workflows/ci.yml").read_text())["jobs"]
    parts = jobs["tests"]["strategy"]["matrix"]["part"]
    assert parts == list(range(1, len(parts) + 1))
    assert list(jobs["tests"]["outputs"]) == [f"part_{number}" for number in parts]
    assert jobs["check"]["needs"] == ["code", "tests", "app-and-server"]
    assert jobs["check"]["if"].startswith("always()")
