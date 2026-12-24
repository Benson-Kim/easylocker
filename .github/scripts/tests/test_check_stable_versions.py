import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check_stable_versions import main


def project(root: Path, locked: str = "1.2.3", node: dict[str, str] | None = None) -> Path:
    for directory, lockfile in (("requirements", "dev.txt"), (".github/requirements", "tools.txt")):
        (root / directory).mkdir(parents=True)
        (root / directory / "main.in").write_text("# tools\nSome_Package[extra]>=1\n")
        (root / directory / lockfile).write_text(f"some-package=={locked} \\\n    --hash=x\n")
    (root / "package.json").write_text(json.dumps({"dependencies": node or {}}))
    return root


def test_accepts_stable_releases(tmp_path: Path) -> None:
    node = {"next": "16.5.3", "@easylocker/rules": "file:../../packages/rules"}
    assert main(project(tmp_path, node=node)) == 0


@pytest.mark.parametrize("version", ["1.2.3a1", "1.2.3b2", "1.2.3rc1", "1.2.3.dev4"])
def test_rejects_python_pre_releases(tmp_path: Path, version: str) -> None:
    assert main(project(tmp_path, locked=version)) == 1


def test_rejects_a_requirement_missing_from_the_lockfile(tmp_path: Path) -> None:
    root = project(tmp_path)
    (root / "requirements" / "extra.in").write_text("not-locked\n")
    assert main(root) == 1


@pytest.mark.parametrize(
    "version", ["17.0.0-canary.4", "5.0.0-rc.1", "^16.5.3", "latest", "*", "github:org/repo"]
)
def test_rejects_unstable_or_inexact_node_versions(tmp_path: Path, version: str) -> None:
    assert main(project(tmp_path, node={"next": version})) == 1


def test_rejects_a_workspace_package_from_a_registry(tmp_path: Path) -> None:
    assert main(project(tmp_path, node={"@easylocker/rules": "1.0.0"})) == 1


def test_ignores_installed_packages(tmp_path: Path) -> None:
    root = project(tmp_path)
    installed = root / "node_modules" / "x"
    installed.mkdir(parents=True)
    (installed / "package.json").write_text(json.dumps({"dependencies": {"y": "^1.0.0-beta"}}))
    assert main(root) == 0
