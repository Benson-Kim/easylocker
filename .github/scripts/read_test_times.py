"""Reads the log of a run from stdin and prints how long each test takes, by file."""

import json
import re
import sys

LINE = re.compile(r"\btime (\d+\.\d{3}) (\S+\.py)$", re.MULTILINE)


def read(log: str) -> dict[str, float]:
    return {file: float(seconds) for seconds, file in sorted(LINE.findall(log), key=lambda f: f[1])}


if __name__ == "__main__":
    times = read(sys.stdin.read())
    if not times:
        sys.exit("the log has no times")
    print(json.dumps(times, indent=2))
