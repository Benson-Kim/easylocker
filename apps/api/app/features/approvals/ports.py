from collections.abc import Collection
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.approvals.domain import Approval, ApprovalKind


class Approvals(Protocol):
    """Every read locks the row until the transaction ends."""

    def add(self, approval: Approval) -> None:
        """Raises Conflict when someone else just asked for the same."""

    def find(self, kinds: Collection[ApprovalKind], approval_id: UUID) -> Approval | None: ...

    def open_for(self, kind: ApprovalKind, subject_id: UUID) -> Approval | None: ...

    def save(self, approval: Approval, expected_version: int) -> None: ...


class ValidFor(Protocol):
    def at(self, now: datetime) -> timedelta: ...
