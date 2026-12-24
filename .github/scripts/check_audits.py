import argparse
import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass, fields
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


class InvalidInput(Exception):
    pass


@dataclass(frozen=True)
class Advisory:
    package: str
    ids: frozenset[str]
    detail: str


@dataclass(frozen=True)
class AuditException:
    id: str
    package: str
    reason: str
    owner: str
    expires: str

    @classmethod
    def parse(cls, entry: Any) -> "AuditException":
        names = {field.name for field in fields(cls)}
        if not isinstance(entry, dict) or set(entry) != names:
            raise InvalidInput(f"an exception needs exactly {sorted(names)}: {entry}")
        if not all(isinstance(value, str) and value.strip() for value in entry.values()):
            raise InvalidInput(f"every exception field needs text: {entry}")
        try:
            date.fromisoformat(entry["expires"])
        except ValueError as error:
            raise InvalidInput(f"expires must be a date such as 2027-03-31: {entry}") from error
        return cls(**entry)

    def covers(self, advisory: Advisory) -> bool:
        return self.package == advisory.package and self.id in advisory.ids

    def is_expired(self, today: date) -> bool:
        return today > date.fromisoformat(self.expires)


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InvalidInput(f"{path} is not a readable JSON report: {error}") from error


def npm_advisories(report: Any) -> Iterator[Advisory]:
    if not isinstance(report, dict) or "vulnerabilities" not in report:
        raise InvalidInput(f"npm audit did not finish: {str(report)[:300]}")
    for vulnerability in report["vulnerabilities"].values():
        for cause in vulnerability["via"]:
            if isinstance(cause, dict):
                identifier = cause["url"].rstrip("/").rsplit("/", 1)[-1]
                yield Advisory(cause["name"], frozenset({identifier}), cause["title"])


def python_advisories(report: Any) -> Iterator[Advisory]:
    if not isinstance(report, dict) or "dependencies" not in report:
        raise InvalidInput(f"pip-audit did not finish: {str(report)[:300]}")
    for dependency in report["dependencies"]:
        if "skip_reason" in dependency:
            raise InvalidInput(f"pip-audit skipped {dependency['name']}")
        for found in dependency["vulns"]:
            fixed = ", ".join(found["fix_versions"]) or "no release"
            identifiers = frozenset({found["id"], *found["aliases"]})
            yield Advisory(dependency["name"], identifiers, f"fixed in {fixed}")


def problems_in(
    advisories: set[Advisory], exceptions: list[AuditException], today: date
) -> Iterator[str]:
    for advisory in sorted(advisories, key=lambda item: (item.package, sorted(item.ids))):
        if not any(exception.covers(advisory) for exception in exceptions):
            yield f"{advisory.package}: {', '.join(sorted(advisory.ids))}: {advisory.detail}"
    for exception in exceptions:
        if exception.is_expired(today):
            yield f"exception {exception.id} for {exception.package} expired {exception.expires}"
        if not any(exception.covers(advisory) for advisory in advisories):
            yield f"exception {exception.id} for {exception.package} matches nothing; remove it"


def main(arguments: list[str], today: date) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--npm", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--exceptions", type=Path, required=True)
    options = parser.parse_args(arguments)
    try:
        entries = read_json(options.exceptions)
        if not isinstance(entries, list):
            raise InvalidInput(f"{options.exceptions} must hold a list")
        exceptions = [AuditException.parse(entry) for entry in entries]
        advisories = {
            *npm_advisories(read_json(options.npm)),
            *python_advisories(read_json(options.python)),
        }
    except InvalidInput as error:
        print(error, file=sys.stderr)
        return 1
    problems = list(problems_in(advisories, exceptions, today))
    for message in problems:
        print(message, file=sys.stderr)
    if not problems:
        print(f"no open advisories; {len(exceptions)} exception(s) in force")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], datetime.now(timezone.utc).date()))
