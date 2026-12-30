"""Object storage held in memory, for tests."""

from hashlib import sha256

from app.features.identity.domain.document import StoredObject


class InMemoryDocumentStore:
    def __init__(self) -> None:
        self._files: dict[str, StoredObject] = {}

    def put(self, key: str, content: bytes, mime: str) -> None:
        self._files[key] = StoredObject(key, sha256(content).digest(), mime, len(content))

    def describe(self, object_key: str) -> StoredObject | None:
        return self._files.get(object_key)
