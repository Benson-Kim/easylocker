import json
from pathlib import Path
from typing import Any

import pytest
from check_stable_versions import main


def project(root: Path, locked: str = "1.2.3", **sections: Any) -> Path:
    for directory, lockfile in (("requirements", "dev.txt"), (".github/requirements", "tools.txt")):
        (root / directory).mkdir(parents=True)
        (root / directory / "main.in").write_text("# tools\nSome_Package[extra]>=1  # why\n")
        (root / directory / lockfile).write_text(f"some-package=={locked} \\\n    --hash=x\n")
    rules = root / "packages" / "rules"
    rules.mkdir(parents=True)
    (rules / "package.json").write_text("{}")
    (root / "package.json").write_text(json.dumps({"workspaces": ["packages/*"], **sections}))
    return root


def with_requirement(root: Path, line: str) -> Path:
    (project(root) / "requirements" / "extra.in").write_text(f"{line}\n")
    return root


def test_accepts_stable_releases(tmp_path: Path) -> None:
    dependencies = {"next": "16.5.3", "@easylocker/rules": "file:packages/rules"}
    overrides = {"a": {"b": "1.0.0", ".": "2.0.0"}, "c": "$next"}
    assert main(project(tmp_path, dependencies=dependencies, overrides=overrides)) == 0


@pytest.mark.parametrize("version", ["1.2.3a1", "1.2.3b2", "1.2.3rc1", "1.2.3.dev4"])
def test_rejects_python_pre_releases(tmp_path: Path, version: str) -> None:
    assert main(project(tmp_path, locked=version)) == 1


@pytest.mark.parametrize(
    "line",
    [
        "not-locked",
        "some-package>=999",
        "--pre",
        "--extra-index-url https://packages.example.net/simple",
        "-e git+https://example.net/x.git",
        "git+https://example.net/x.git",
        "some-package @ git+https://example.net/x.git",
        "-r ../other.in",
        "-r missing.in",
        "-c main.in",
    ],
)
def test_rejects_requirement_lines_that_escape_the_check(
    tmp_path: Path, line: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(with_requirement(tmp_path, line)) == 1
    assert "extra.in:1:" in capsys.readouterr().err


def test_accepts_an_include_from_the_same_folder(tmp_path: Path) -> None:
    assert main(with_requirement(tmp_path, "-r main.in")) == 0


def test_checks_every_locked_version_of_a_package(tmp_path: Path) -> None:
    root = project(tmp_path)
    lockfile = root / "requirements" / "dev.txt"
    lockfile.write_text("some-package==2.0.0rc1 ; python_version < '3.11'\nsome-package==1.2.3\n")
    assert main(root) == 1


@pytest.mark.parametrize(
    "section", ["dependencies", "devDependencies", "optionalDependencies", "peerDependencies"]
)
@pytest.mark.parametrize(
    "version", ["17.0.0-canary.4", "5.0.0-rc.1", "^16.5.3", "latest", "next", "*", "github:a/b"]
)
def test_rejects_unstable_or_inexact_node_versions(
    tmp_path: Path, section: str, version: str
) -> None:
    assert main(project(tmp_path, **{section: {"x": version}})) == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"x": "1.0.0-beta.1"},
        {"parent": {"x": "^1.0.0"}},
        {"parent": {"child": {"x": "next"}}},
        {"x": "$undeclared"},
    ],
)
def test_rejects_unstable_overrides(tmp_path: Path, overrides: dict[str, Any]) -> None:
    assert main(project(tmp_path, overrides=overrides)) == 1


@pytest.mark.parametrize("version", ["1.0.0", "file:../outside.tgz", "file:packages", "file:/tmp"])
def test_rejects_a_workspace_package_from_elsewhere(tmp_path: Path, version: str) -> None:
    assert main(project(tmp_path, dependencies={"@easylocker/rules": version})) == 1


def test_checks_a_workspace_in_a_folder_named_dist(tmp_path: Path) -> None:
    root = project(tmp_path)
    folder = root / "packages" / "dist"
    folder.mkdir()
    (folder / "package.json").write_text(json.dumps({"dependencies": {"x": "1.0.0-beta.1"}}))
    assert main(root) == 1


def test_ignores_installed_packages(tmp_path: Path) -> None:
    root = project(tmp_path)
    installed = root / "node_modules" / "x"
    installed.mkdir(parents=True)
    (installed / "package.json").write_text(json.dumps({"dependencies": {"y": "^1.0.0-beta"}}))
    assert main(root) == 0
