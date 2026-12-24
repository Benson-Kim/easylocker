from dataclasses import dataclass, fields, replace
from typing import Any, ClassVar, TypeVar

from device_sim.encoding import framed, framed_unchecked, sha256_hex
from device_sim.errors import NotCanonicalError
from device_sim.signing import PublicKey, SigningKey

FORMAT_VERSION = 1

MessageT = TypeVar("MessageT", bound="SignedMessage")


@dataclass(frozen=True, kw_only=True)
class SignedMessage:
    """What every signed message shares: its format, its algorithm, its key and its signature.

    The signature covers all other fields, so none of the three can be swapped.
    """

    DOMAIN: ClassVar[str]

    v: int = FORMAT_VERSION
    alg: str = ""
    key_id: str = ""
    signature: str = ""

    def body(self) -> dict[str, Any]:
        """Everything the signature and the hash cover."""
        return {"v": self.v, "alg": self.alg, "key_id": self.key_id, **self._content()}

    def _content(self) -> dict[str, Any]:
        shared = {field.name for field in fields(SignedMessage)}
        return {
            field.name: getattr(self, field.name)
            for field in fields(self)
            if field.name not in shared
        }

    def message_hash(self) -> str:
        """Leaves the signature out, so signing the same message twice cannot fork a chain."""
        return sha256_hex(self._bytes_as_sent())

    def signed_with(self: MessageT, key: SigningKey) -> MessageT:
        addressed = replace(self, alg=key.public.alg, key_id=key.public.key_id)
        return replace(addressed, signature=key.sign(addressed._bytes_as_sent()))

    def is_signed_by(self, key: PublicKey) -> bool:
        if (self.alg, self.key_id) != (key.alg, key.key_id):
            return False
        try:
            return key.verifies(framed(self.DOMAIN, self.body()), self.signature)
        except NotCanonicalError:
            return False

    def to_wire(self) -> dict[str, Any]:
        return {**self.body(), "signature": self.signature}

    def _bytes_as_sent(self) -> bytes:
        """A faulty release signs even a body that has no canonical form."""
        try:
            return framed(self.DOMAIN, self.body())
        except NotCanonicalError:
            return framed_unchecked(self.DOMAIN, self.body())
