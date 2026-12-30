import shutil
from pathlib import Path

import pytest
from guard_support import SCRIPTS, TOOLS, run

SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
OTHER = "0" * 40


def test_a_replaced_tool_is_restored_from_its_verified_archive(
    tmp_path: Path, gitleaks: Path
) -> None:
    for archive in TOOLS.glob("gitleaks_*.tar.gz"):
        shutil.copy(archive, tmp_path)
    (tmp_path / "gitleaks").write_text("#!/bin/sh\necho replaced\n")
    assert run(SCRIPTS / "install-tool.sh", "gitleaks", tmp_path).returncode == 0
    assert (tmp_path / "gitleaks").read_bytes() == gitleaks.read_bytes()


def test_a_download_with_the_wrong_checksum_is_refused(tmp_path: Path) -> None:
    curl = tmp_path / "stub" / "curl"
    curl.parent.mkdir()
    curl.write_text('#!/bin/sh\nwhile [ "$1" != --output ]; do shift; done\necho wrong > "$2"\n')
    curl.chmod(0o755)
    target = tmp_path / "bin"
    environment = {"PATH": f"{curl.parent}:/usr/bin:/bin"}
    done = run(SCRIPTS / "install-tool.sh", "gitleaks", target, env=environment)
    assert done.returncode == 1
    assert list(target.iterdir()) == []


@pytest.mark.parametrize(
    ("listing", "expected"),
    [
        (f"{SHA}\\trefs/tags/v1.0.0\\n", 0),
        (f"{OTHER}\\trefs/tags/v1.0.0\\n{SHA}\\trefs/tags/v1.0.0^{{}}\\n", 0),
        (f"{OTHER}\\trefs/tags/v1.0.0\\n", 1),
        ("", 1),
    ],
    ids=["tag", "annotated-tag", "other-commit", "no-tag"],
)
def test_a_pin_must_match_its_version(tmp_path: Path, listing: str, expected: int) -> None:
    git = tmp_path / "git"
    git.write_text(f"#!/bin/sh\nprintf '{listing}'\n")
    git.chmod(0o755)
    environment = {"PATH": f"{tmp_path}:/usr/bin:/bin"}
    pins = f"actions/checkout {SHA} v1.0.0\n"
    done = run(SCRIPTS / "verify-pins.sh", stdin=pins, env=environment)
    assert done.returncode == expected
