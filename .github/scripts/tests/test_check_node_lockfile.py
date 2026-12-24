import json
from pathlib import Path
from typing import Any

from check_node_lockfile import main


def entry(name: str, **fields: Any) -> dict[str, Any]:
    source = f"https://registry.npmjs.org/{name}/-/{name}-1.0.0.tgz"
    return {"resolved": source, "integrity": "sha512-x", **fields}


def lockfile(folder: Path, **changes: Any) -> Path:
    packages = {
        "": {"dependencies": {"parent": "1.0.0"}},
        "apps/web": {"dependencies": {"parent": "1.0.0"}},
        "node_modules/web": {"resolved": "apps/web", "link": True},
        "node_modules/parent": entry("parent", dependencies={"child": "^1.0.0"}),
        "node_modules/child": entry("child"),
        **changes,
    }
    kept = {location: package for location, package in packages.items() if package is not None}
    path = folder / "package-lock.json"
    path.write_text(json.dumps({"packages": kept}))
    return path


def test_accepts_a_complete_lockfile(tmp_path: Path) -> None:
    assert main(lockfile(tmp_path)) == 0


def test_accepts_a_nested_dependency(tmp_path: Path) -> None:
    nested = {"node_modules/child": None, "node_modules/parent/node_modules/child": entry("child")}
    assert main(lockfile(tmp_path, **nested)) == 0


def test_rejects_a_dependency_dropped_from_the_lockfile(tmp_path: Path) -> None:
    dropped = {"node_modules/child": None, "node_modules/other/node_modules/child": entry("child")}
    assert main(lockfile(tmp_path, **dropped)) == 1


def test_rejects_a_package_from_another_host(tmp_path: Path) -> None:
    other = entry("child", resolved="https://packages.example.net/child-1.0.0.tgz")
    assert main(lockfile(tmp_path, **{"node_modules/child": other})) == 1


def test_rejects_a_package_without_an_integrity_hash(tmp_path: Path) -> None:
    unverified = {"resolved": entry("child")["resolved"]}
    assert main(lockfile(tmp_path, **{"node_modules/child": unverified})) == 1
