import hashlib
import json
from collections.abc import Mapping
from typing import Any

JsonObject = Mapping[str, Any]


def _refuse_floats(value: object) -> None:
    if isinstance(value, float):
        raise TypeError("signed messages carry whole numbers only")
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("signed messages have text keys only")
            _refuse_floats(item)
    elif isinstance(value, list | tuple):
        for item in value:
            _refuse_floats(item)


def canonical_json(value: JsonObject) -> bytes:
    """RFC 8785 for the subset used here: objects, arrays, text, whole numbers, booleans, null."""
    _refuse_floats(value)
    text = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return text.encode("utf-8")


def framed(domain: str, body: JsonObject) -> bytes:
    """The bytes that are hashed and signed. The domain keeps message types apart."""
    return domain.encode("ascii") + b"\n" + canonical_json(body)


def digest(domain: str, body: JsonObject) -> str:
    return hashlib.sha256(framed(domain, body)).hexdigest()
