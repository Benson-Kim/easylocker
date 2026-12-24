from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID


@dataclass(frozen=True)
class AuditRecord:
    action: str
    subject_kind: str
    subject_id: UUID
    snapshot: Mapping[str, Any]
    schema_version: int = 1


class AuditTrail(Protocol):
    def record(self, entry: AuditRecord) -> None: ...


class Outbox(Protocol):
    def enqueue(
        self, topic: str, payload: Mapping[str, Any], *, available_at: datetime | None = None
    ) -> None: ...
