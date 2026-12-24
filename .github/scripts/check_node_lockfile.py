import json
import sys
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import Any

REGISTRY = "https://registry.npmjs.org/"


def lookup_paths(location: str, name: str) -> Iterator[str]:
    folder = PurePosixPath(location)
    for parent in [folder, *folder.parents]:
        if parent.name != "node_modules":
            yield str(parent / "node_modules" / name)


def problems_in(packages: dict[str, dict[str, Any]]) -> Iterator[str]:
    for location, package in packages.items():
        source = package.get("resolved", "")
        if "node_modules/" in location and not package.get("link"):
            if not source.startswith(REGISTRY):
                yield f"{location} is not resolved from {REGISTRY}"
            if not package.get("integrity"):
                yield f"{location} has no integrity hash"
        for name in package.get("dependencies", {}):
            if not any(path in packages for path in lookup_paths(location, name)):
                yield f"{location or 'the root package'} needs {name}, which is not in the lockfile"


def main(path: Path) -> int:
    packages = json.loads(path.read_text(encoding="utf-8"))["packages"]
    problems = list(problems_in(packages))
    for message in problems:
        print(f"{path}: {message}", file=sys.stderr)
    if not problems:
        print(f"all {len(packages)} lockfile entries are complete and come from the registry")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "package-lock.json")))
