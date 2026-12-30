import hashlib
import hmac
import json
import secrets
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.features.identity.domain.login_code import DIGITS, LoginCode
from app.features.identity.domain.organisation import SealedTaxId
from app.features.identity.ports import TaxId
from app.shared.keys import KeyRing
from app.shared.reference import ALPHABET
from app.shared.secret import Secret

ORGANISATION_CODE_LENGTH = 8
NONCE_BYTES = 12
VERSION_BYTES = 4
SHOWN = 3


class Argon2Passwords:
    """Argon2id with the memory-light settings OWASP recommends: a burst of sign-ins, one for
    each database connection, stays under 300 MB."""

    def __init__(self) -> None:
        self._hasher = PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1)
        self._nobody = self._hasher.hash(secrets.token_urlsafe(32))

    def hash(self, password: Secret) -> str:
        return self._hasher.hash(password.reveal())

    def matches(self, password_hash: str | None, password: Secret) -> bool:
        try:
            right = self._hasher.verify(password_hash or self._nobody, password.reveal())
        except (VerificationError, InvalidHashError):
            return False
        return right and password_hash is not None

    def is_outdated(self, password_hash: str) -> bool:
        return self._hasher.check_needs_rehash(password_hash)


class RandomTokens:
    """The token is 256 random bits, so a plain hash of it cannot be guessed back."""

    def new(self) -> tuple[Secret, bytes]:
        token = Secret(secrets.token_urlsafe(32))
        return token, self.hash(token)

    def hash(self, token: Secret) -> bytes:
        return hashlib.sha256(token.reveal().encode()).digest()


class KeyedCodes:
    """Six digits are easily guessed from a plain hash, so the stored value needs the key. It is
    bound to its row, so it proves nothing for another person or an earlier code."""

    def __init__(self, keys: KeyRing) -> None:
        self._keys = keys

    def new(self, code_id: UUID, user_id: UUID) -> Secret:
        message = b"sign-in-digits\0" + code_id.bytes + user_id.bytes
        drawn = hmac.digest(self._keys.keys[self._keys.current], message, "sha256")
        return Secret(f"{int.from_bytes(drawn, 'big') % 10**DIGITS:0{DIGITS}d}")

    def sign(self, code_id: UUID, user_id: UUID, code: Secret) -> bytes:
        return self._sign(self._keys.keys[self._keys.current], code_id, user_id, code)

    def matches(self, stored: LoginCode, code: Secret) -> bool:
        found = False
        for key in self._keys.keys.values():
            signed = self._sign(key, stored.id, stored.user_id, code)
            found |= hmac.compare_digest(signed, stored.code_hmac)
        return found

    def _sign(self, key: bytes, code_id: UUID, user_id: UUID, code: Secret) -> bytes:
        message = b"sign-in-code\0" + code_id.bytes + user_id.bytes + code.reveal().encode()
        return hmac.digest(key, message, "sha256")


class RandomOrganisationCodes:
    def new(self) -> str:
        return "".join(secrets.choice(ALPHABET) for _ in range(ORGANISATION_CODE_LENGTH))


class UnreadableTaxId(Exception):
    """The key it was encrypted with is gone, or the stored bytes were changed or moved."""


class EncryptedTaxIds:
    """AES-256-GCM, bound to its organisation so that a ciphertext copied to another row cannot
    be read. The index is made with a key of its own and never changes with the others."""

    def __init__(self, keys: KeyRing, index_key: bytes) -> None:
        self._current = keys.current
        self._ciphers = {
            version: AESGCM(HKDF(SHA256(), 32, None, b"tax-id").derive(key))
            for version, key in keys.keys.items()
        }
        self._index_key = index_key

    def seal(self, organisation_id: UUID, country: str, tax_id: TaxId) -> SealedTaxId:
        version = self._current.to_bytes(VERSION_BYTES, "big")
        nonce = secrets.token_bytes(NONCE_BYTES)
        plain = json.dumps([tax_id.kind, tax_id.value.reveal()]).encode()
        bound = version + organisation_id.bytes
        sealed = self._ciphers[self._current].encrypt(nonce, plain, bound)
        indexed = json.dumps([country, tax_id.kind, tax_id.value.reveal()]).encode()
        index = hmac.digest(self._index_key, indexed, "sha256")
        return SealedTaxId(version + nonce + sealed, index)

    def open(self, organisation_id: UUID, sealed: SealedTaxId) -> TaxId:
        version = sealed.ciphertext[:VERSION_BYTES]
        nonce = sealed.ciphertext[VERSION_BYTES : VERSION_BYTES + NONCE_BYTES]
        body = sealed.ciphertext[VERSION_BYTES + NONCE_BYTES :]
        cipher = self._ciphers.get(int.from_bytes(version, "big"))
        if cipher is None:
            raise UnreadableTaxId("no key for this version")
        try:
            plain = cipher.decrypt(nonce, body, version + organisation_id.bytes)
        except InvalidTag:
            raise UnreadableTaxId("the stored value does not decrypt") from None
        kind, value = json.loads(plain)
        return TaxId(kind, Secret(value))

    def masked(self, organisation_id: UUID, sealed: SealedTaxId) -> str:
        value = self.open(organisation_id, sealed).value.reveal()
        shown = value[-SHOWN:] if len(value) > SHOWN * 2 else ""
        return "•" * (len(value) - len(shown)) + shown
