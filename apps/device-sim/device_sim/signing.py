import hashlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from device_sim.encoding import JsonObject, framed
from device_sim.entropy import SeededEntropy


class PublicKey:
    def __init__(self, raw: bytes) -> None:
        self._key = Ed25519PublicKey.from_public_bytes(raw)
        self.hex = raw.hex()
        self.fingerprint = hashlib.sha256(raw).hexdigest()

    def accepts(self, domain: str, body: JsonObject, signature: str) -> bool:
        try:
            self._key.verify(bytes.fromhex(signature), framed(domain, body))
        except (InvalidSignature, ValueError):
            return False
        return True


class SigningKey:
    def __init__(self, seed: bytes) -> None:
        self._key = Ed25519PrivateKey.from_private_bytes(seed)
        self.public = PublicKey(self._key.public_key().public_bytes_raw())

    @classmethod
    def generate(cls, entropy: SeededEntropy) -> "SigningKey":
        return cls(entropy.bytes(32))

    def sign(self, domain: str, body: JsonObject) -> str:
        return self._key.sign(framed(domain, body)).hex()
