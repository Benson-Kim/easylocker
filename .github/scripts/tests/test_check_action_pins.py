import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check_action_pins import main

SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
DIGEST = "a" * 64


def workflow(root: Path, step: str) -> Path:
    directory = root / ".github" / "workflows"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "ci.yml").write_text(
        f"on: pull_request\njobs:\n  a:\n    runs-on: x\n    steps:\n      - {step}\n"
    )
    return root


@pytest.mark.parametrize(
    "step",
    [
        f"uses: actions/checkout@{SHA} # v7.0.1",
        f'uses: "actions/checkout@{SHA}" # v7.0.1',
        "uses: ./.github/actions/setup",
        f"uses: docker://alpine@sha256:{DIGEST}",
        "run: 'echo uses: actions/checkout@v4'",
    ],
)
def test_accepts_pinned_references(tmp_path: Path, step: str) -> None:
    assert main(workflow(tmp_path, step)) == 0


@pytest.mark.parametrize(
    "step",
    [
        "uses: actions/checkout@v4",
        "uses: actions/checkout@main",
        "uses: actions/checkout",
        f"uses: actions/checkout@{SHA[:12]} # v7.0.1",
        f"uses: actions/checkout@{SHA}",
        f"uses: actions/checkout@v4 # {SHA}",
        "uses: docker://alpine:3.25",
        "{ uses: actions/checkout@v4 }",
        '"uses": actions/checkout@v4',
    ],
)
def test_rejects_unpinned_references(tmp_path: Path, step: str) -> None:
    assert main(workflow(tmp_path, step)) == 1


def test_rejects_unpinned_reusable_workflow(tmp_path: Path) -> None:
    root = workflow(tmp_path, "run: 'true'")
    path = root / ".github" / "workflows" / "reuse.yaml"
    path.write_text("jobs:\n  a:\n    uses: org/repo/.github/workflows/x.yml@main\n")
    assert main(root) == 1


def test_rejects_unpinned_step_in_a_composite_action(tmp_path: Path) -> None:
    root = workflow(tmp_path, "run: 'true'")
    action = root / ".github" / "actions" / "setup" / "action.yml"
    action.parent.mkdir(parents=True)
    action.write_text("runs:\n  using: composite\n  steps:\n    - uses: actions/cache@v5\n")
    assert main(root) == 1


def test_fails_when_there_is_nothing_to_check(tmp_path: Path) -> None:
    assert main(tmp_path) == 1
