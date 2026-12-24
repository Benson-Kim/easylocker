import json
import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

LOCKFILES = {
    Path("requirements"): "dev.txt",
    Path(".github/requirements"): "tools.txt",
}
NODE_SECTIONS = ("dependencies", "devDependencies", "optionalDependencies")
WORKSPACE_SCOPE = "@easylocker/"
SKIPPED_DIRECTORIES = {"node_modules", ".git", ".venv", ".make", ".next", ".expo", "dist"}
STABLE_SEMVER = re.compile(r"\d+\.\d+\.\d+(\+[0-9A-Za-z.-]+)?")
LOCKED = re.compile(r"^([A-Za-z0-9._-]+)==([^\s;\\]+)", re.MULTILINE)


def direct_requirements(path: Path) -> Iterator[Requirement]:
    for line in path.read_text(encoding="utf-8").splitlines():
        text = re.sub(r"(^|\s)#.*$", "", line).strip()
        if text and not text.startswith("-"):
            yield Requirement(text)


def python_problems(root: Path) -> Iterator[str]:
    for directory, lockfile in LOCKFILES.items():
        lock_path = root / directory / lockfile
        locked = {
            canonicalize_name(name): version
            for name, version in LOCKED.findall(lock_path.read_text(encoding="utf-8"))
        }
        for path in sorted((root / directory).glob("*.in")):
            for requirement in direct_requirements(path):
                version = locked.get(canonicalize_name(requirement.name))
                if version is None:
                    yield f"{path}: {requirement.name} is missing from {lock_path}"
                elif Version(version).is_prerelease:
                    yield f"{path}: {requirement.name} resolves to pre-release {version}"


def manifests(root: Path) -> Iterator[Path]:
    for directory, children, files in os.walk(root):
        children[:] = sorted(set(children) - SKIPPED_DIRECTORIES)
        if "package.json" in files:
            yield Path(directory) / "package.json"


def node_problem(name: str, version: str) -> str | None:
    if name.startswith(WORKSPACE_SCOPE):
        return None if version.startswith("file:") else "must resolve from a local path"
    if not STABLE_SEMVER.fullmatch(version):
        return "is not an exact stable version"
    return None


def node_problems(root: Path) -> Iterator[str]:
    for path in manifests(root):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for section in NODE_SECTIONS:
            for name, version in manifest.get(section, {}).items():
                found = node_problem(name, version)
                if found:
                    yield f"{path}: {name} {version} {found}"


def main(root: Path) -> int:
    problems = [*python_problems(root), *node_problems(root)]
    for message in problems:
        print(message, file=sys.stderr)
    if not problems:
        print("every direct dependency is a stable release")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
