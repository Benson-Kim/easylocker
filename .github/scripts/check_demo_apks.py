"""Compares the demo that people install with the one that the emulated phone walks through."""

import sys
import zipfile
from pathlib import Path

WALKED = "x86_64"
#: The number of each processor in the header of a library, as the ELF format gives it.
MACHINES = {"arm64-v8a": 183, "armeabi-v7a": 40, WALKED: 62}
PHONES = tuple(abi for abi in MACHINES if abi != WALKED)
MAGIC = b"\x7fELF"


def entries(apk: Path) -> dict[str, zipfile.ZipInfo]:
    with zipfile.ZipFile(apk) as archive:
        return {info.filename: info for info in archive.infolist() if not info.is_dir()}


def libraries(names: dict[str, zipfile.ZipInfo], abi: str) -> set[str]:
    start = f"lib/{abi}/"
    return {name.removeprefix(start) for name in names if name.startswith(start)}


def fault_in(archive: zipfile.ZipFile, name: str, abi: str) -> str | None:
    with archive.open(name) as library:
        header = library.read(20)
    if not header:
        return f"{name} is empty"
    if not header.startswith(MAGIC) or len(header) < 20:
        return f"{name} is not a library"
    machine = int.from_bytes(header[18:20], "little")
    return None if machine == MACHINES[abi] else f"{name} is for another processor: {machine}"


def check(phones: Path, walked: Path) -> list[str]:
    """What is wrong with the two files, in words. Nothing when the list is empty."""
    ours, theirs = entries(phones), entries(walked)
    wanted = libraries(theirs, WALKED)
    problems = [] if wanted else [f"{walked.name} holds no library for {WALKED}"]
    for abi in PHONES:
        missing = sorted(wanted - libraries(ours, abi))
        problems += [f"lib/{abi}/{name} is missing" for name in missing]
    for apk, abis in ((phones, PHONES), (walked, (WALKED,))):
        with zipfile.ZipFile(apk) as archive:
            for abi in abis:
                found = (
                    fault_in(archive, f"lib/{abi}/{name}", abi)
                    for name in sorted(libraries(entries(apk), abi))
                )
                problems += [fault for fault in found if fault]
    return problems + differences(ours, theirs)


def differences(ours: dict[str, zipfile.ZipInfo], theirs: dict[str, zipfile.ZipInfo]) -> list[str]:
    """Everything but the libraries and the signature has to be the same, byte for byte."""

    def rest(names: dict[str, zipfile.ZipInfo]) -> dict[str, int]:
        apart = ("lib/", "META-INF/")
        return {name: info.CRC for name, info in names.items() if not name.startswith(apart)}

    left, right = rest(ours), rest(theirs)
    return [
        f"{name} is not the same in both"
        for name in sorted(left.keys() | right.keys())
        if left.get(name) != right.get(name)
    ]


def main(phones: Path, walked: Path) -> int:
    problems = check(phones, walked)
    for problem in problems:
        print(f"::error::{problem}")
    if problems:
        return 1
    names = entries(phones)
    for abi in PHONES:
        print(f"{abi}: {len(libraries(names, abi))} libraries")
    print(
        f"{WALKED}: {len(libraries(entries(walked), WALKED))} libraries, and nothing else differs"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
