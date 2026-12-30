from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.features.locations.domain.location import Location
from app.shared.errors import Conflict, Forbidden, StaleVersion

BUSINESS_PERMIT = "business permit"
NEVER_WAIVED = frozenset({BUSINESS_PERMIT})
"""What the law asks for, whoever agrees to go without it."""


def require_what_is_never_waived(missing: Collection[str]) -> None:
    without = NEVER_WAIVED & set(missing)
    if without:
        raise Conflict(
            f"This place needs a checked {', '.join(sorted(without))} before it opens. Nobody can"
            " agree to go without it.",
            code="cannot_be_waived",
        )


class RequestStatus(str, Enum):
    OPEN = "open"
    APPROVED = "approved"
    DECLINED = "declined"
    LAPSED = "lapsed"


@dataclass
class ActivationRequest:
    """One person asks to open a location before its records exist, and another decides.

    It holds for the location exactly as it was when the request was made. waived names the
    records both people know to be missing.
    """

    id: UUID
    organisation_id: UUID
    location_id: UUID
    location_version: int
    waived: tuple[str, ...]
    reason: str = field(repr=False)
    requested_by: UUID
    status: RequestStatus
    decided_by: UUID | None
    decided_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def ask(
        cls, location: Location, missing: Collection[str], reason: str, by: UUID, now: datetime
    ) -> "ActivationRequest":
        location.require_interim_activation()
        if not missing:
            raise Conflict(
                "No record is missing. Activate the location directly.", code="nothing_to_waive"
            )
        require_what_is_never_waived(missing)
        return cls(
            id=uuid4(),
            organisation_id=location.organisation_id,
            location_id=location.id,
            location_version=location.version,
            waived=tuple(sorted(missing)),
            reason=reason,
            requested_by=by,
            status=RequestStatus.OPEN,
            decided_by=None,
            decided_at=None,
            version=1,
            created_at=now,
            updated_at=now,
        )

    def concerns(self, location: Location) -> bool:
        return self.location_id == location.id and self.location_version == location.version

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def approve(self, location: Location, by: UUID, now: datetime) -> None:
        self._require_open()
        if by == self.requested_by:
            raise Forbidden(
                "Someone else has to approve a request that you made.", code="second_person_needed"
            )
        if not self.concerns(location):
            raise StaleVersion("The location changed after this was asked. Ask again.")
        self._decide(RequestStatus.APPROVED, by, now)

    def decline(self, by: UUID, now: datetime) -> None:
        self._require_open()
        self._decide(RequestStatus.DECLINED, by, now)

    def lapse(self, now: datetime) -> None:
        """The location changed, so nobody can approve this any more."""
        self._require_open()
        self.status = RequestStatus.LAPSED
        self._touch(now)

    def snapshot(self) -> dict[str, Any]:
        return {
            "location_id": str(self.location_id),
            "location_version": self.location_version,
            "waived": list(self.waived),
            "status": self.status.value,
            "requested_by": str(self.requested_by),
        }

    def _require_open(self) -> None:
        if self.status is not RequestStatus.OPEN:
            raise Conflict(f"This request was already {self.status.value}.", code="request_closed")

    def _decide(self, status: RequestStatus, by: UUID, now: datetime) -> None:
        self.status = status
        self.decided_by = by
        self.decided_at = now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
