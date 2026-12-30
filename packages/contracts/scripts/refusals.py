"""Every code that the server puts into a refusal, read from its source. The OpenAPI document knows
them only as text."""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path


def words_in(node: ast.AST | None) -> Iterator[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, ast.IfExp):
        yield from words_in(node.body)
        yield from words_in(node.orelse)


def codes_in(tree: ast.AST) -> Iterator[str]:
    """`code="..."` of an error, `code = "..."` of its class, and what the kernel answers with."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for word in node.keywords:
                if word.arg == "code":
                    yield from words_in(word.value)
            if isinstance(node.func, ast.Name) and node.func.id == "error_response":
                yield from words_in(node.args[1] if len(node.args) > 1 else None)
        elif isinstance(node, ast.ClassDef):
            for line in node.body:
                target = line.targets[0] if isinstance(line, ast.Assign) else None
                if isinstance(target, ast.Name) and target.id == "code":
                    yield from words_in(line.value)  # type: ignore[union-attr]
        elif isinstance(node, ast.Assign | ast.AnnAssign) and isinstance(node.value, ast.Dict):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(one, ast.Name) and one.id == "CODE_BY_STATUS" for one in targets):
                for value in node.value.values:
                    yield from words_in(value)


if __name__ == "__main__":
    app = Path(sys.argv[1])
    found = {code for path in app.rglob("*.py") for code in codes_in(ast.parse(path.read_text()))}
    sys.stdout.write("\n".join(sorted(found)))
