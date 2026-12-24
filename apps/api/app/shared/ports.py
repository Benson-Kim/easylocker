from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID


@dataclass(frozen=True)
class Subject:
    kind: str
    id: UUID


@dataclass(frozen=True)
class Topic:
    """The name of an event. Declare each one once, as a constant in its feature's events module."""

    name: str


@dataclass(frozen=True)
class AuditRecord:
    """Snapshots carry changed field names and non-personal values. Sensitive names are refused."""

    action: str
    subject: Subject
    snapshot: Mapping[str, Any]
    schema_version: int = 1


class AuditTrail(Protocol):
    def record(self, entry: AuditRecord) -> None: ...


class Outbox(Protocol):
    def enqueue(
        self,
        topic: Topic,
        payload: Mapping[str, Any],
        *,
        subject: Subject | None = None,
        available_at: datetime | None = None,
    ) -> None:
        """Write one row for each consumer of the topic. Payloads carry ids, not personal data.

        Ordered consumers receive a subject's events in the order they were written, which matches
        commit order only if the caller holds the lock on that subject's row while writing.
        """
