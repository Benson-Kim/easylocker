import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from typing_extensions import Self

MIN_KEY_LENGTH = 32
PLACEHOLDER = "CHANGE_ME"
_ENTRY = re.compile(r"([1-9]\d{0,8}):(\S+)")


@dataclass(frozen=True)
class KeyRing:
    """Secret keys with versions, so that a key can be replaced while the old one still reads."""

    current: int
    keys: Mapping[int, bytes] = field(repr=False)

    @classmethod
    def parse(cls, value: str) -> Self:
        """Reads "2:newest-key,1:older-key". The first key is used for new work; the others only
        for what was made with them."""
        keys: dict[int, bytes] = {}
        for entry in value.split(","):
            match = _ENTRY.fullmatch(entry.strip())
            if match is None:
                raise ValueError("write each key as VERSION:KEY, separated by commas")
            version, key = int(match[1]), match[2]
            if len(key) < MIN_KEY_LENGTH or PLACEHOLDER in key:
                raise ValueError(
                    f"key {version} must be {MIN_KEY_LENGTH} or more random characters"
                )
            if version in keys:
                raise ValueError(f"key version {version} appears twice")
            keys[version] = key.encode()
        return cls(current=next(iter(keys)), keys=keys)
