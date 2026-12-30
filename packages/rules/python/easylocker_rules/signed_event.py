"""The receiving side of the signed device event, as `vectors/signed_event` fixes it.

It reads, hashes and verifies. It never signs, so no private key belongs near it.
"""

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal, get_args

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from easylocker_rules.errors import InvalidRuleInputError

Algorithm = Literal["ed25519", "p256"]

FORMAT_VERSION = 1
GENESIS_HASH = "0" * 64
EVENT_DOMAIN = "easylocker/device-event/v1"
LARGEST_INTEGER = 2**53 - 1
DEEPEST_LEVEL = 16
PUBLISHED_TEST_KEY_IDS = frozenset(
    {"711f8b84609fb18b5075262826708014", "8484bd28b2c7f4e4ba3fcf8d6fa9c437"}
)
"""Keys whose private half is in the vectors. Anyone can sign with them, so never pair one."""

_KEY_ID_LENGTH = 32
_P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
_P256_POINT_BYTES = 65
_NAME = re.compile(r"[a-z][a-z0-9_]*")
_SIGNATURE = re.compile(r"[0-9a-f]{128}")
_PUBLIC_KEY = re.compile(r"[0-9a-f]{64}|[0-9a-f]{130}")


def canonical_json(value: Any) -> bytes:
    """The one byte form of a signed message. Raises InvalidRuleInputError when there is none."""
    _require_canonical(value, 1)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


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
        raise InvalidRuleInputError("not readable as JSON with whole numbers") from error
    _require_canonical(value, 1)
    return value


def _require_canonical(value: object, level: int) -> None:
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, int):
        if abs(value) > LARGEST_INTEGER:
            raise InvalidRuleInputError("a whole number is beyond 2^53 - 1")
    elif isinstance(value, str):
        _require_unicode(value)
    elif not isinstance(value, dict | list):
        raise InvalidRuleInputError(
            "only text, whole numbers, booleans, null, lists and objects have a canonical form"
        )
    elif level > DEEPEST_LEVEL:
        raise InvalidRuleInputError(f"more than {DEEPEST_LEVEL} levels deep")
    elif isinstance(value, dict):
        for name, item in value.items():
            if not isinstance(name, str) or _NAME.fullmatch(name) is None:
                raise InvalidRuleInputError("a field name is not lower-case snake case")
            _require_canonical(item, level + 1)
    else:
        for item in value:
            _require_canonical(item, level + 1)


def _require_unicode(text: str) -> None:
    try:
        text.encode()
    except UnicodeEncodeError as error:
        raise InvalidRuleInputError("text holds half of a surrogate pair") from error


def _without_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise InvalidRuleInputError("a field name is repeated")
    return fields


def _refuse_number(text: str) -> None:
    raise InvalidRuleInputError(f"{text} is not a whole number")


def _ed25519_verifies(public: bytes, message: bytes, signature: bytes) -> None:
    Ed25519PublicKey.from_public_bytes(public).verify(signature, message)


def _p256_verifies(public: bytes, message: bytes, signature: bytes) -> None:
    """The signature is r then s. A high s is refused, or one event would have two signatures."""
    r, s = int.from_bytes(signature[:32], "big"), int.from_bytes(signature[32:], "big")
    if not (0 < r < _P256_ORDER and 0 < s <= _P256_ORDER // 2):
        raise InvalidSignature
    key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public)
    key.verify(encode_dss_signature(r, s), message, ec.ECDSA(hashes.SHA256()))


def _require_p256_point(public: bytes) -> None:
    if len(public) != _P256_POINT_BYTES:
        raise ValueError("a P-256 public key is an uncompressed point of 65 bytes")
    ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public)


_REQUIRE_PUBLIC: Mapping[Algorithm, Callable[[bytes], object]] = MappingProxyType(
    {"ed25519": Ed25519PublicKey.from_public_bytes, "p256": _require_p256_point}
)
_VERIFY: Mapping[Algorithm, Callable[[bytes, bytes, bytes], None]] = MappingProxyType(
    {"ed25519": _ed25519_verifies, "p256": _p256_verifies}
)


@dataclass(frozen=True)
class PublicKey:
    """A key as it was registered. A message never decides which algorithm or key checks it."""

    alg: Algorithm
    raw: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if self.alg not in get_args(Algorithm):
            raise InvalidRuleInputError("the algorithm is not one of the known names")
        try:
            _REQUIRE_PUBLIC[self.alg](self.raw)
        except ValueError as error:
            raise InvalidRuleInputError("the public key does not fit its algorithm") from error

    @classmethod
    def from_hex(cls, alg: Algorithm, text: str) -> "PublicKey":
        """Lower-case hexadecimal only, so that one key has one spelling."""
        if not isinstance(text, str) or _PUBLIC_KEY.fullmatch(text) is None:
            raise InvalidRuleInputError("a public key is 32 or 65 bytes in lower-case hexadecimal")
        return cls(alg, bytes.fromhex(text))

    @property
    def fingerprint(self) -> bytes:
        return hashlib.sha256(self.raw).digest()

    @property
    def key_id(self) -> str:
        return self.fingerprint.hex()[:_KEY_ID_LENGTH]

    @property
    def is_published(self) -> bool:
        return self.key_id in PUBLISHED_TEST_KEY_IDS

    def verifies(self, message: bytes, signature: str) -> bool:
        if _SIGNATURE.fullmatch(signature) is None:
            return False
        try:
            _VERIFY[self.alg](self.raw, message, bytes.fromhex(signature))
        except InvalidSignature:
            return False
        return True


def _matching(pattern: str) -> Callable[[object], bool]:
    compiled = re.compile(pattern)
    return lambda value: isinstance(value, str) and compiled.fullmatch(value) is not None


def _whole(least: int, most: int = LARGEST_INTEGER) -> Callable[[object], bool]:
    return lambda value: type(value) is int and least <= value <= most


def _short_text(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 200


_FIELDS: Mapping[str, Callable[[object], bool]] = MappingProxyType(
    {
        "v": _whole(FORMAT_VERSION, FORMAT_VERSION),
        "alg": lambda value: value in get_args(Algorithm),
        "key_id": _matching(r"[0-9a-f]{32}"),
        "device_id": _short_text,
        "sequence": _whole(1),
        "kind": _matching(r"[A-Z][A-Z_]{0,63}"),
        "payload": lambda value: isinstance(value, dict),
        "occurred_at_ms": _whole(0),
        "idempotency_key": _short_text,
        "prev_hash": _matching(r"[0-9a-f]{64}"),
        "signature": _matching(_SIGNATURE.pattern),
    }
)


@dataclass(frozen=True)
class SignedEvent:
    v: int
    alg: Algorithm
    key_id: str
    device_id: str
    sequence: int
    kind: str
    payload: Mapping[str, Any]
    occurred_at_ms: int
    idempotency_key: str
    prev_hash: str
    signature: str

    @property
    def signed_bytes(self) -> bytes:
        body = {name: getattr(self, name) for name in _FIELDS if name != "signature"}
        return EVENT_DOMAIN.encode() + b"\n" + canonical_json(body)

    @property
    def hash(self) -> str:
        """Leaves the signature out, so signing the same event twice cannot fork a chain."""
        return hashlib.sha256(self.signed_bytes).hexdigest()

    def is_signed_by(self, key: PublicKey) -> bool:
        if (self.alg, self.key_id) != (key.alg, key.key_id):
            return False
        return key.verifies(self.signed_bytes, self.signature)


def read_event(data: object) -> SignedEvent | None:
    """An event someone else sent. None unless it has exactly the fields of the format."""
    if not isinstance(data, dict) or data.keys() != _FIELDS.keys():
        return None
    if not all(fits(data[name]) for name, fits in _FIELDS.items()):
        return None
    try:
        _require_canonical(data, 1)
    except InvalidRuleInputError:
        return None
    return SignedEvent(**data)
