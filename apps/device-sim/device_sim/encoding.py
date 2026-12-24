import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

from device_sim.errors import NotCanonicalError

JsonObject = Mapping[str, Any]

LARGEST_INTEGER = 2**53 - 1
DEEPEST_LEVEL = 16
_NAME = re.compile(r"[a-z][a-z0-9_]*")


def _require_canonical(value: object, level: int = 1) -> None:
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, int):
        if abs(value) > LARGEST_INTEGER:
            raise NotCanonicalError("a whole number is beyond 2^53 - 1")
    elif isinstance(value, str):
        _require_unicode(value)
    elif not isinstance(value, Mapping | list | tuple):
        raise NotCanonicalError("only text, whole numbers, booleans, null, lists and objects")
    elif level > DEEPEST_LEVEL:
        raise NotCanonicalError(f"more than {DEEPEST_LEVEL} levels deep")
    elif isinstance(value, Mapping):
        for name, item in value.items():
            if not isinstance(name, str) or _NAME.fullmatch(name) is None:
                raise NotCanonicalError("a field name is not lower-case snake case")
            _require_canonical(item, level + 1)
    else:
        for item in value:
            _require_canonical(item, level + 1)


def _require_unicode(text: str) -> None:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as error:
        raise NotCanonicalError("text holds half of a surrogate pair") from error


def compact_json(value: JsonObject) -> bytes:
    """The canonical layout without its limits, for storage, output and faulty messages."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8", "surrogatepass"
    )


def canonical_json(value: JsonObject) -> bytes:
    """The one byte form of a signed message. Raises NotCanonicalError when there is none."""
    _require_canonical(value)
    return compact_json(value)


def read_json(text: str | bytes) -> Any:
    """Parse JSON and refuse what two parsers could read differently."""
    try:
        value = json.loads(
            text,
            object_pairs_hook=_without_repeats,
            parse_float=_refuse_number,
            parse_constant=_refuse_number,
        )
    except (ValueError, RecursionError) as error:
        raise NotCanonicalError("not readable as JSON with whole numbers") from error
    _require_canonical(value)
    return value


def _without_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise NotCanonicalError("a field name is repeated")
    return fields


def _refuse_number(text: str) -> None:
    raise NotCanonicalError(f"{text} is not a whole number")


def framed(domain: str, body: JsonObject) -> bytes:
    """The bytes that are hashed and signed. The domain keeps message types apart."""
    return _with_domain(domain, canonical_json(body))


def framed_unchecked(domain: str, body: JsonObject) -> bytes:
    """What a faulty release would sign when the body has no canonical form."""
    return _with_domain(domain, compact_json(body))


def _with_domain(domain: str, body: bytes) -> bytes:
    return domain.encode("ascii") + b"\n" + body


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
