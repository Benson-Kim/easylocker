import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

LOCKFILES = {
    Path("requirements"): "dev.txt",
    Path(".github/requirements"): "tools.txt",
}
NODE_SECTIONS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")
WORKSPACE_SCOPE = "@easylocker/"
STABLE_SEMVER = re.compile(r"\d+\.\d+\.\d+(\+[0-9A-Za-z.-]+)?")
LOCKED = re.compile(r"^([A-Za-z0-9._-]+)==([^\s;\\]+)", re.MULTILINE)
INCLUDE = re.compile(r"-r\s+(?P<file>[^/\s]+)")


def locked_versions(path: Path) -> dict[str, list[Version]]:
    locked: dict[str, list[Version]] = {}
    for name, version in LOCKED.findall(path.read_text(encoding="utf-8")):
        locked.setdefault(canonicalize_name(name), []).append(Version(version))
    return locked


def requirement_problems(
    text: str, directory: Path, locked: dict[str, list[Version]]
) -> Iterator[str]:
    if text.startswith("-"):
        include = INCLUDE.fullmatch(text)
        if not include:
            yield f"'{text}' is not allowed; only '-r <file in this folder>' is"
        elif not (directory / include["file"]).is_file() or not include["file"].endswith(".in"):
            yield f"'{text}' does not name a .in file in this folder"
        return
    try:
        requirement = Requirement(text)
    except InvalidRequirement:
        yield f"'{text}' is not a named requirement"
        return
    if requirement.url:
        yield f"{requirement.name} comes from a URL instead of the package index"
        return
    versions = locked.get(canonicalize_name(requirement.name))
    if not versions:
        yield f"{requirement.name} is missing from the lockfile"
        return
    for version in versions:
        if version.is_prerelease:
            yield f"{requirement.name} resolves to pre-release {version}"
        elif version not in requirement.specifier:
            yield f"{requirement.name} is locked at {version}, outside '{requirement.specifier}'"


def python_problems(root: Path) -> Iterator[str]:
    for folder, lockfile in LOCKFILES.items():
        directory = root / folder
        locked = locked_versions(directory / lockfile)
        for path in sorted(directory.glob("*.in")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                text = re.sub(r"(^|\s)#.*$", "", line).strip()
                if text:
                    for problem in requirement_problems(text, directory, locked):
                        yield f"{path}:{number}: {problem}"


def workspace_folders(root: Path) -> list[Path]:
    declared = json.loads((root / "package.json").read_text(encoding="utf-8")).get("workspaces", [])
    return [folder.resolve() for pattern in declared for folder in sorted(root.glob(pattern))]


def override_entries(overrides: dict[str, Any]) -> Iterator[tuple[str, str]]:
    for name, value in overrides.items():
        if isinstance(value, dict):
            yield from override_entries(value)
        else:
            yield name, value


def node_problem(name: str, version: str, folder: Path, workspaces: list[Path]) -> str | None:
    if name.startswith(WORKSPACE_SCOPE):
        local = version.startswith("file:")
        if local and (folder / version.removeprefix("file:")).resolve() in workspaces:
            return None
        return "must resolve to a workspace folder"
    if not STABLE_SEMVER.fullmatch(version):
        return "is not an exact stable version"
    return None


def node_problems(root: Path) -> Iterator[str]:
    workspaces = workspace_folders(root)
    for folder in [root, *workspaces]:
        path = folder / "package.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        direct = [entry for section in NODE_SECTIONS for entry in manifest.get(section, {}).items()]
        names = {name for name, _ in direct}
        overridden = [
            (name, version)
            for name, version in override_entries(manifest.get("overrides", {}))
            if not (version.startswith("$") and version.removeprefix("$") in names)
        ]
        for name, version in [*direct, *overridden]:
            problem = node_problem(name, version, folder, workspaces)
            if problem:
                yield f"{path}: {name} {version} {problem}"


def main(root: Path) -> int:
    problems = [*python_problems(root), *node_problems(root)]
    for message in problems:
        print(message, file=sys.stderr)
    if not problems:
        print("every direct dependency is a stable release")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
