import zipfile
from pathlib import Path

import check_demo_apks as guard
import pytest

LIBRARIES = ("libreactnative.so", "libhermes.so")
SCREENS = {"assets/index.android.bundle": b"screens", "classes.dex": b"code"}


def library(abi: str) -> bytes:
    return guard.MAGIC + bytes(14) + guard.MACHINES[abi].to_bytes(2, "little") + b"code"


def apk(path: Path, abis: tuple[str, ...], changed: dict[str, bytes | None]) -> Path:
    files: dict[str, bytes | None] = {
        f"lib/{abi}/{name}": library(abi) for abi in abis for name in LIBRARIES
    }
    files |= SCREENS | {"META-INF/CERT.RSA": path.name.encode()} | changed
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in files.items():
            if content is not None:
                archive.writestr(name, content)
    return path


def problems(tmp_path: Path, changed: dict[str, bytes | None]) -> list[str]:
    phones = apk(tmp_path / "phones.apk", guard.PHONES, changed)
    return guard.check(phones, apk(tmp_path / "walked.apk", (guard.WALKED,), {}))


def test_two_builds_that_differ_only_in_the_processor_are_fine(tmp_path: Path) -> None:
    assert problems(tmp_path, {}) == []


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        ({"lib/arm64-v8a/libhermes.so": None}, "lib/arm64-v8a/libhermes.so is missing"),
        ({"lib/armeabi-v7a/libhermes.so": b""}, "lib/armeabi-v7a/libhermes.so is empty"),
        ({"lib/arm64-v8a/libhermes.so": b"words"}, "lib/arm64-v8a/libhermes.so is not a library"),
        (
            {"lib/arm64-v8a/libhermes.so": library("x86_64")},
            "lib/arm64-v8a/libhermes.so is for another processor: 62",
        ),
        ({"classes.dex": b"other"}, "classes.dex is not the same in both"),
        ({"assets/more": b"more"}, "assets/more is not the same in both"),
    ],
)
def test_it_says_what_is_wrong(tmp_path: Path, changed: dict[str, bytes | None], said: str) -> None:
    assert problems(tmp_path, changed) == [said]


def test_a_walked_build_without_libraries_proves_nothing(tmp_path: Path) -> None:
    phones = apk(tmp_path / "phones.apk", guard.PHONES, {})
    walked = apk(tmp_path / "walked.apk", (), {})
    assert guard.check(phones, walked) == ["walked.apk holds no library for x86_64"]
