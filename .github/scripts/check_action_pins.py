import re
import sys
from collections.abc import Iterator
from pathlib import Path

import yaml

COMMIT_PIN = re.compile(r"[^@\s]+@[0-9a-f]{40}")
IMAGE_PIN = re.compile(r"docker://[^@\s]+@sha256:[0-9a-f]{64}")
VERSION_COMMENT = re.compile(r"\s+#\s*v\d+\.\d+\.\d+\s*$")


def definition_files(root: Path) -> list[Path]:
    github = root / ".github"
    candidates = [
        *github.glob("workflows/*"),
        *github.glob("actions/**/action.*"),
        *root.glob("action.*"),
    ]
    return sorted(path for path in candidates if path.suffix in {".yml", ".yaml"})


def references(node: yaml.Node | None) -> Iterator[yaml.ScalarNode]:
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            if key.value == "uses" and isinstance(value, yaml.ScalarNode):
                yield value
            else:
                yield from references(value)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            yield from references(item)


def problem(reference: str, rest_of_line: str) -> str | None:
    if reference.startswith("./"):
        return None
    if reference.startswith("docker://"):
        return None if IMAGE_PIN.fullmatch(reference) else "is not pinned to an image digest"
    if not COMMIT_PIN.fullmatch(reference):
        return "is not pinned to a full commit SHA"
    if not VERSION_COMMENT.fullmatch(rest_of_line):
        return "has no trailing version comment such as '# v1.2.3'"
    return None


def problems_in(path: Path) -> Iterator[str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    for node in references(yaml.compose(text, Loader=yaml.SafeLoader)):
        rest_of_line = lines[node.end_mark.line][node.end_mark.column :]
        found = problem(node.value, rest_of_line)
        if found:
            yield f"{path}:{node.start_mark.line + 1}: {node.value} {found}"


def main(root: Path) -> int:
    files = definition_files(root)
    if not files:
        print(f"no workflow files found under {root}", file=sys.stderr)
        return 1
    problems = [message for path in files for message in problems_in(path)]
    for message in problems:
        print(message, file=sys.stderr)
    if not problems:
        print(f"every action in {len(files)} file(s) is pinned")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
