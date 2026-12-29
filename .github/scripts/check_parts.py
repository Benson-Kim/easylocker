"""Passes only when every job passed and the parts together ran every test that there is."""

import json
import os
import sys
from collections.abc import Mapping
from typing import Any


def faults(needs: Mapping[str, Any]) -> list[str]:
    found = [
        f"{job} ended with {need['result']}"
        for job, need in needs.items()
        if need["result"] != "success"
    ]
    if found:
        return found
    outputs = {name: value for need in needs.values() for name, value in need["outputs"].items()}
    total = int(outputs.pop("collected", "") or 0)
    parts = [json.loads(value) for value in outputs.values() if value]
    if not total or not parts:
        return ["no number of tests was reported"]
    expected = list(range(1, parts[0]["parts"] + 1))
    if sorted(part["part"] for part in parts) != expected:
        found.append(f"{len(parts)} of {len(expected)} parts reported")
    if len({(part["parts"], part["digest"]) for part in parts}) > 1:
        found.append("the parts did not collect the same tests")
    found += [
        f"part {part['part']} collected {part['collected']} tests, not {total}"
        for part in parts
        if part["collected"] != total
    ]
    ran = sum(part["ran"] for part in parts)
    if ran != total:
        found.append(f"{total} tests were collected and {ran} ran; a skipped test did not run")
    return found


def main() -> int:
    found = faults(json.loads(os.environ["NEEDS"]))
    print("\n".join(found) or "every test ran, and every part passed")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
