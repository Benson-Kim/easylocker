import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from device_sim.recordings import field_app_files
from device_sim.scenarios import SCENARIOS

EXIT_MISMATCH = 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m device_sim",
        description="Play a device scenario and write its batches and expected outcomes.",
    )
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="name every scenario")
    run = actions.add_parser("run", help="play one scenario")
    run.add_argument("scenario", choices=sorted(SCENARIOS), metavar="scenario")
    run.add_argument("--seed", default="1", help="same seed, same bytes (default: 1)")
    run.add_argument("--out", type=Path, help="write JSON lines here instead of to the screen")
    record = actions.add_parser("record", help="write the field app's recordings and seeds")
    record.add_argument("folder", type=Path)
    return parser


def _list() -> int:
    for scenario in SCENARIOS.values():
        proves = ", ".join(
            (*scenario.chaos_rows, *([f"example {scenario.example}"] if scenario.example else ()))
        )
        print(f"{scenario.name:26} {proves:16} {scenario.summary}")
    return 0


def _run(name: str, seed: str, out: Path | None) -> int:
    run = SCENARIOS[name].run(seed)
    problems = run.stage.mismatches()
    if problems:
        print(
            "The declared outcomes do not match the custody rule:",
            *problems,
            sep="\n  ",
            file=sys.stderr,
        )
        return EXIT_MISMATCH
    data = b"".join(run.json_lines())
    if out is None:
        sys.stdout.buffer.write(data)
    else:
        out.write_bytes(data)
    return 0


def _record(folder: Path) -> int:
    for name, content in field_app_files():
        (folder / name).write_bytes(content)
    return 0


def main(arguments: Sequence[str] | None = None) -> int:
    options = _parser().parse_args(arguments)
    if options.action == "list":
        return _list()
    if options.action == "record":
        return _record(options.folder)
    return _run(options.scenario, options.seed, options.out)


if __name__ == "__main__":
    sys.exit(main())
