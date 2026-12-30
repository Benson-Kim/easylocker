import argparse
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml

COMMIT_PIN = re.compile(r"(?P<repository>[\w.-]+/[\w.-]+)(?:/[^@\s]+)?@(?P<sha>[0-9a-f]{40})")
IMAGE_PIN = re.compile(r"(?:docker://)?[^@\s]+@sha256:[0-9a-f]{64}")
VERSION_COMMENT = re.compile(r"\s+#\s*(?P<version>v\d+\.\d+\.\d+)\s*")


@dataclass(frozen=True)
class Pin:
    repository: str
    sha: str
    version: str


def values(node: yaml.Node | None, key: str) -> Iterator[yaml.Node]:
    if isinstance(node, yaml.MappingNode):
        for name, value in node.value:
            if name.value == key:
                yield value


def children(node: yaml.Node | None) -> Iterator[yaml.Node]:
    if isinstance(node, yaml.MappingNode):
        for _, value in node.value:
            yield value
    elif isinstance(node, yaml.SequenceNode):
        yield from node.value


def action_nodes(node: yaml.Node | None) -> Iterator[yaml.Node]:
    yield from values(node, "uses")
    for child in children(node):
        yield from action_nodes(child)


def image_nodes(document: yaml.Node | None) -> Iterator[yaml.Node]:
    for jobs in values(document, "jobs"):
        for job in children(jobs):
            for container in values(job, "container"):
                if isinstance(container, yaml.MappingNode):
                    yield from values(container, "image")
                else:
                    yield container
            for services in values(job, "services"):
                for service in children(services):
                    yield from values(service, "image")
    for runs in values(document, "runs"):
        yield from values(runs, "image")


def entry_points(root: Path) -> list[Path]:
    github = root / ".github"
    candidates = [
        *github.glob("workflows/*"),
        *github.glob("actions/**/action.*"),
        *root.glob("action.*"),
    ]
    return sorted(path for path in candidates if path.suffix in {".yml", ".yaml"})


class PinCheck:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.problems: list[str] = []
        self.pins: set[Pin] = set()
        self.visited: set[Path] = set()

    def run(self) -> None:
        files = entry_points(self.root)
        if not files:
            self.problems.append(f"no workflow files found under {self.root}")
        for path in files:
            self.check_file(path)

    def check_file(self, path: Path) -> None:
        path = path.resolve()
        if path in self.visited:
            return
        self.visited.add(path)
        text = path.read_text(encoding="utf-8")
        try:
            document = yaml.compose(text, Loader=yaml.SafeLoader)
        except yaml.YAMLError as error:
            self.problems.append(f"{path}: cannot be read as one YAML document: {error}")
            return
        lines = text.splitlines()
        for node in action_nodes(document):
            self.check_action(path, lines, node)
        for node in image_nodes(document):
            if not (isinstance(node, yaml.ScalarNode) and IMAGE_PIN.fullmatch(node.value)):
                self.report(path, node, "image is not pinned to a digest")

    def check_action(self, path: Path, lines: list[str], node: yaml.Node) -> None:
        if not isinstance(node, yaml.ScalarNode) or node.style in {"|", ">"}:
            self.report(path, node, "'uses' must be plain text on one line")
        elif node.value.startswith("./"):
            self.follow(path, node)
        elif node.value.startswith("docker://"):
            if not IMAGE_PIN.fullmatch(node.value):
                self.report(path, node, "is not pinned to an image digest")
        else:
            self.check_commit(path, lines, node)

    def check_commit(self, path: Path, lines: list[str], node: yaml.ScalarNode) -> None:
        pin = COMMIT_PIN.fullmatch(node.value)
        if not pin:
            self.report(path, node, "is not pinned to a full commit SHA")
            return
        end = node.end_mark
        comment = VERSION_COMMENT.fullmatch(lines[end.line][end.column :])
        if not comment:
            self.report(path, node, "has no trailing version comment such as '# v1.2.3'")
            return
        self.pins.add(Pin(pin["repository"], pin["sha"], comment["version"]))

    def follow(self, path: Path, node: yaml.ScalarNode) -> None:
        target = (self.root / node.value).resolve()
        if not target.is_relative_to(self.root):
            self.report(path, node, "points outside the repository")
            return
        candidates = [target, target / "action.yml", target / "action.yaml"]
        found = [candidate for candidate in candidates if candidate.is_file()]
        if not found:
            self.report(path, node, "has no action file in this repository")
        for candidate in found:
            self.check_file(candidate)

    def report(self, path: Path, node: yaml.Node, reason: str) -> None:
        subject = f"{node.value.strip()} " if isinstance(node, yaml.ScalarNode) else ""
        location = f"{path.relative_to(self.root)}:{node.start_mark.line + 1}"
        self.problems.append(f"{location}: {subject}{reason}")


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", type=Path, default=Path())
    parser.add_argument("--list", action="store_true", help="print repository, SHA and version")
    options = parser.parse_args(arguments)
    check = PinCheck(options.root)
    check.run()
    for message in check.problems:
        print(message, file=sys.stderr)
    if check.problems:
        return 1
    if options.list:
        for pin in sorted(check.pins, key=lambda pin: (pin.repository, pin.version)):
            print(pin.repository, pin.sha, pin.version)
    else:
        print(f"every action and image in {len(check.visited)} file(s) is pinned")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
