import hashlib
import hmac

from app.shared.keys import KeyRing


class RequestHasher(KeyRing):
    """Keyed, because a plain hash of a body lets anyone holding the database guess the codes and
    passwords that were in it."""

    def sign(self, message: bytes, version: int) -> bytes | None:
        """None when this server no longer has that key."""
        key = self.keys.get(version)
        return hmac.digest(key, message, hashlib.sha256) if key is not None else None
