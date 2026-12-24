from pathlib import Path

import pytest
from check_action_pins import main as check

SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
DIGEST = "a" * 64


def main(root: Path) -> int:
    return check([str(root)])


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


def job(root: Path, body: str) -> Path:
    workflow(root, "run: 'true'")
    path = root / ".github" / "workflows" / "images.yml"
    path.write_text(f"jobs:\n  a:\n    runs-on: x\n{body}")
    return root


@pytest.mark.parametrize(
    "body",
    [
        "    container: node:latest\n",
        "    container:\n      image: node:26\n",
        "    container: ${{ matrix.image }}\n",
        "    services:\n      cache:\n        image: redis:latest\n",
        "    services:\n      env:\n        image: redis:8.12.2-alpine\n",
    ],
)
def test_rejects_images_without_a_digest(tmp_path: Path, body: str) -> None:
    assert main(job(tmp_path, body)) == 1


@pytest.mark.parametrize(
    "body",
    [
        f"    container: node:26@sha256:{DIGEST}\n",
        f"    container:\n      image: node@sha256:{DIGEST}\n",
        f"    services:\n      cache:\n        image: redis:8@sha256:{DIGEST}\n",
        "    env:\n      image: not-a-container\n",
    ],
)
def test_accepts_images_with_a_digest(tmp_path: Path, body: str) -> None:
    assert main(job(tmp_path, body)) == 0


def local_action(root: Path, folder: str, content: str) -> Path:
    action = root / folder / "action.yml"
    action.parent.mkdir(parents=True)
    action.write_text(content)
    return workflow(root, f"uses: ./{folder}")


@pytest.mark.parametrize(
    "content",
    [
        "runs:\n  using: composite\n  steps:\n    - uses: actions/cache@v5\n",
        "runs:\n  using: docker\n  image: docker://alpine:latest\n",
        "runs:\n  using: docker\n  image: Dockerfile\n",
        "runs:\n  using: composite\n  steps:\n    - uses: ./tools/missing\n",
    ],
)
def test_follows_local_actions_anywhere(tmp_path: Path, content: str) -> None:
    assert main(local_action(tmp_path, "tools/setup", content)) == 1


def test_accepts_pinned_local_actions_that_refer_to_each_other(tmp_path: Path) -> None:
    content = f"""runs:
  using: composite
  steps:
    - uses: ./tools/setup
    - uses: actions/cache@{SHA} # v5.0.0
"""
    assert main(local_action(tmp_path, "tools/setup", content)) == 0


def test_rejects_a_local_action_outside_the_repository(tmp_path: Path) -> None:
    root = tmp_path / "repository"
    outside = tmp_path / "elsewhere" / "action.yml"
    outside.parent.mkdir()
    outside.write_text("runs:\n  using: composite\n  steps: []\n")
    assert main(workflow(root, "uses: ./../elsewhere")) == 1


def test_explains_a_folded_reference(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(workflow(tmp_path, f"uses: >-\n          actions/checkout@{SHA}")) == 1
    assert ".github/workflows/ci.yml:6:" in capsys.readouterr().err


def test_explains_a_file_with_two_documents(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = workflow(tmp_path, "run: 'true'")
    (root / ".github" / "workflows" / "two.yml").write_text("a: 1\n---\nb: 2\n")
    assert main(root) == 1
    assert "two.yml" in capsys.readouterr().err


def test_lists_pins_for_verification(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = workflow(tmp_path, f"uses: github/codeql-action/init@{SHA} # v4.1.0")
    assert check([str(root), "--list"]) == 0
    assert capsys.readouterr().out == f"github/codeql-action {SHA} v4.1.0\n"
