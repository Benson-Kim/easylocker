import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from check_audits import main

TODAY = date(2027, 1, 10)
CLEAN_NPM: dict[str, Any] = {"vulnerabilities": {}}
CLEAN_PYTHON: dict[str, Any] = {"dependencies": [{"name": "ok", "version": "1", "vulns": []}]}
NPM = {
    "vulnerabilities": {
        "expo": {"via": ["minimatch"]},
        "minimatch": {
            "via": [
                {
                    "name": "minimatch",
                    "title": "slow patterns",
                    "url": "https://github.com/advisories/GHSA-aaaa-bbbb-cccc",
                }
            ]
        },
    }
}
PYTHON = {
    "dependencies": [
        {
            "name": "filelock",
            "version": "4.1.0",
            "vulns": [{"id": "CVE-1", "aliases": ["GHSA-1"], "fix_versions": []}],
        }
    ]
}


def exception(**changes: Any) -> dict[str, Any]:
    return {
        "id": "GHSA-aaaa-bbbb-cccc",
        "package": "minimatch",
        "reason": "build time only",
        "owner": "maintainer",
        "expires": "2027-01-10",
        **changes,
    }


def audit(folder: Path, npm: Any = CLEAN_NPM, python: Any = CLEAN_PYTHON, listed: Any = ()) -> int:
    arguments = []
    for name, content in (("npm", npm), ("python", python), ("exceptions", listed)):
        path = folder / f"{name}.json"
        path.write_text(content if isinstance(content, str) else json.dumps(content))
        arguments += [f"--{name}", str(path)]
    return main(arguments, TODAY)


def test_passes_without_advisories(tmp_path: Path) -> None:
    assert audit(tmp_path) == 0


@pytest.mark.parametrize("reports", [{"npm": NPM}, {"python": PYTHON}])
def test_fails_on_an_unlisted_advisory(tmp_path: Path, reports: dict[str, Any]) -> None:
    assert audit(tmp_path, **reports) == 1


def test_accepts_a_listed_advisory_until_its_last_day(tmp_path: Path) -> None:
    assert audit(tmp_path, npm=NPM, listed=[exception()]) == 0


@pytest.mark.parametrize("identifier", ["CVE-1", "GHSA-1"])
def test_matches_python_advisories_by_id_or_alias(tmp_path: Path, identifier: str) -> None:
    listed = [exception(id=identifier, package="filelock")]
    assert audit(tmp_path, python=PYTHON, listed=listed) == 0


@pytest.mark.parametrize(
    "listed",
    [
        exception(expires="2027-01-09"),
        exception(package="expo"),
        exception(id="GHSA-other"),
        exception(reason=" "),
        exception(expires="soon"),
        {"id": "GHSA-aaaa-bbbb-cccc", "package": "minimatch"},
    ],
)
def test_rejects_expired_unrelated_or_incomplete_exceptions(
    tmp_path: Path, listed: dict[str, Any]
) -> None:
    assert audit(tmp_path, npm=NPM, listed=[listed]) == 1


def test_rejects_an_exception_that_no_longer_matches(tmp_path: Path) -> None:
    assert audit(tmp_path, listed=[exception()]) == 1


@pytest.mark.parametrize(
    "reports",
    [
        {"npm": ""},
        {"npm": {"error": {"code": "ENOTFOUND"}}},
        {"python": ""},
        {"python": {"dependencies": [{"name": "x", "skip_reason": "not found"}]}},
        {"listed": {}},
    ],
)
def test_fails_when_a_report_is_unusable(tmp_path: Path, reports: dict[str, Any]) -> None:
    assert audit(tmp_path, **reports) == 1
