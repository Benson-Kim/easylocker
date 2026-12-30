from typing import Any
from uuid import UUID

from app.features.access_grants.domain.events import GrantEvent, GrantLocked
from app.features.access_grants.domain.grant import AccessGrant, GrantPurpose
from app.features.access_grants.events import (
    CODE_LOCKED,
    CODE_READY,
    GRANTS_NEEDED,
    HAND_ON_READY,
)
from app.features.access_grants.ports import AccessGrants, Stored
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject


def subject_of(grant_id: UUID) -> Subject:
    return Subject("access_grant", grant_id)


class GrantJournal:
    """Saves a grant together with its audit entry and what has to leave after the commit."""

    def __init__(self, grants: AccessGrants, audit: AuditTrail, outbox: Outbox) -> None:
        self._grants = grants
        self._audit = audit
        self._outbox = outbox

    def add(self, stored: Stored, sealed_code: bytes) -> None:
        self._grants.add(stored.grant, stored.holder, sealed_code)
        self._record("access_grant.issued", stored.grant, stored.version, {})

    def save(
        self, stored: Stored, action: str, events: tuple[GrantEvent, ...] = (), **facts: Any
    ) -> Stored:
        version = self._grants.save(stored)
        self._record(action, stored.grant, version, facts)
        if any(isinstance(event, GrantLocked) for event in events):
            self._record("access_grant.locked", stored.grant, None, {})
            if stored.grant.scope.purpose is GrantPurpose.HANDOVER:
                self._outbox.enqueue(
                    CODE_LOCKED, {}, subject=Subject("parcel", stored.grant.scope.parcel_id)
                )
        return Stored(stored.grant, stored.holder, version)

    def note(self, action: str, grant: AccessGrant, **facts: Any) -> None:
        """For what changes nothing on the grant."""
        self._record(action, grant, None, facts)

    def send_code(self, grant_id: UUID) -> None:
        self._outbox.enqueue(CODE_READY, {}, subject=subject_of(grant_id))

    def send_bundle(self, bundle: UUID) -> None:
        self._outbox.enqueue(HAND_ON_READY, {}, subject=Subject("hand_on", bundle))

    def ask_for_grants(self, parcel_id: UUID) -> None:
        self._outbox.enqueue(GRANTS_NEEDED, {}, subject=Subject("parcel", parcel_id))

    def _record(
        self, action: str, grant: AccessGrant, version: int | None, facts: dict[str, Any]
    ) -> None:
        snapshot = {
            "parcel_id": str(grant.scope.parcel_id),
            "purpose": grant.scope.purpose.value,
            "generation": grant.generation,
            "status": grant.status.value,
            **facts,
        }
        self._audit.record(AuditRecord(action, subject_of(grant.id), snapshot, version=version))
