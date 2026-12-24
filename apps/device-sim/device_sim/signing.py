import re
from collections.abc import Mapping
from types import MappingProxyType
from typing import Literal, Protocol, get_args

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from device_sim.encoding import sha256_hex
from device_sim.entropy import SeededEntropy

Algorithm = Literal["ed25519", "p256"]
ALGORITHMS: tuple[Algorithm, ...] = get_args(Algorithm)
SIGNATURE_TEXT = re.compile(r"[0-9a-f]{128}")
KEY_ID_LENGTH = 32

PUBLISHED_TEST_KEY_IDS = frozenset(
    {"711f8b84609fb18b5075262826708014", "8484bd28b2c7f4e4ba3fcf8d6fa9c437"}
)
"""Keys whose private half is in the shared vectors, so anyone can sign with them."""

P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


class _Scheme(Protocol):
    """One algorithm. Keys and signatures are raw bytes; a signature is always 64."""

    def new_private(self, seed: bytes) -> bytes: ...

    def public_of(self, private: bytes) -> bytes: ...

    def sign(self, private: bytes, message: bytes) -> bytes: ...

    def require_public(self, public: bytes) -> None: ...

    def verifies(self, public: bytes, message: bytes, signature: bytes) -> bool: ...


class _Ed25519:
    def new_private(self, seed: bytes) -> bytes:
        return seed

    def public_of(self, private: bytes) -> bytes:
        return Ed25519PrivateKey.from_private_bytes(private).public_key().public_bytes_raw()

    def sign(self, private: bytes, message: bytes) -> bytes:
        return Ed25519PrivateKey.from_private_bytes(private).sign(message)

    def require_public(self, public: bytes) -> None:
        Ed25519PublicKey.from_public_bytes(public)

    def verifies(self, public: bytes, message: bytes, signature: bytes) -> bool:
        try:
            Ed25519PublicKey.from_public_bytes(public).verify(signature, message)
        except InvalidSignature:
            return False
        return True


class _P256:
    """ECDSA over SHA-256. The signature is r then s, with s in the lower half."""

    _curve = ec.SECP256R1()

    def new_private(self, seed: bytes) -> bytes:
        return (1 + int.from_bytes(seed, "big") % (P256_ORDER - 1)).to_bytes(32, "big")

    def public_of(self, private: bytes) -> bytes:
        return (
            self._private(private)
            .public_key()
            .public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        )

    def sign(self, private: bytes, message: bytes) -> bytes:
        repeatable = ec.ECDSA(hashes.SHA256(), deterministic_signing=True)
        r, s = decode_dss_signature(self._private(private).sign(message, repeatable))
        return r.to_bytes(32, "big") + min(s, P256_ORDER - s).to_bytes(32, "big")

    def require_public(self, public: bytes) -> None:
        if len(public) != 65:
            raise ValueError("a P-256 public key is an uncompressed point of 65 bytes")
        ec.EllipticCurvePublicKey.from_encoded_point(self._curve, public)

    def verifies(self, public: bytes, message: bytes, signature: bytes) -> bool:
        r, s = int.from_bytes(signature[:32], "big"), int.from_bytes(signature[32:], "big")
        if not (0 < r < P256_ORDER and 0 < s <= P256_ORDER // 2):
            return False
        key = ec.EllipticCurvePublicKey.from_encoded_point(self._curve, public)
        try:
            key.verify(encode_dss_signature(r, s), message, ec.ECDSA(hashes.SHA256()))
        except InvalidSignature:
            return False
        return True

    def _private(self, private: bytes) -> ec.EllipticCurvePrivateKey:
        return ec.derive_private_key(int.from_bytes(private, "big"), self._curve)


_SCHEMES: Mapping[Algorithm, _Scheme] = MappingProxyType({"ed25519": _Ed25519(), "p256": _P256()})


class PublicKey:
    """A registered key. Its algorithm comes from the registration, never from a message."""

    def __init__(self, alg: Algorithm, raw: bytes) -> None:
        _SCHEMES[alg].require_public(raw)
        self.alg = alg
        self.hex = raw.hex()
        self.key_id = sha256_hex(raw)[:KEY_ID_LENGTH]
        self._raw = raw

    def verifies(self, message: bytes, signature: str) -> bool:
        return SIGNATURE_TEXT.fullmatch(signature) is not None and _SCHEMES[self.alg].verifies(
            self._raw, message, bytes.fromhex(signature)
        )


class SigningKey:
    def __init__(self, alg: Algorithm, private: bytes) -> None:
        self._private = private
        self.public = PublicKey(alg, _SCHEMES[alg].public_of(private))

    @classmethod
    def generate(cls, entropy: SeededEntropy, alg: Algorithm = "ed25519") -> "SigningKey":
        return cls(alg, _SCHEMES[alg].new_private(entropy.bytes(32)))

    @property
    def private_hex(self) -> str:
        """For recordings. Every key here comes from a public seed and protects nothing."""
        return self._private.hex()

    def sign(self, message: bytes) -> str:
        return _SCHEMES[self.public.alg].sign(self._private, message).hex()
