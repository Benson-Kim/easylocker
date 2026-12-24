import hashlib
import hmac
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

MIN_KEY_LENGTH = 32
PLACEHOLDER = "CHANGE_ME"
_ENTRY = re.compile(r"([1-9]\d{0,8}):(\S+)")


@dataclass(frozen=True)
class RequestHasher:
    """Keyed, because a plain hash of a body lets anyone holding the database guess the codes and
    passwords that were in it."""

    current: int
    keys: Mapping[int, bytes] = field(repr=False)

    @classmethod
    def parse(cls, value: str) -> "RequestHasher":
        """Reads "2:newest-key,1:older-key". The first key signs; the others still verify."""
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

    def sign(self, message: bytes, version: int) -> bytes | None:
        """None when this server no longer has that key."""
        key = self.keys.get(version)
        return hmac.digest(key, message, hashlib.sha256) if key is not None else None
