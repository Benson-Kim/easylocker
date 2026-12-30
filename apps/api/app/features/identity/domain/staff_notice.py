from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion


class StaffNoticeKind(str, Enum):
    """What somebody else of the platform has to know, because nobody else took part in it."""

    EMERGENCY_ADMIN = "emergency_admin"
    FIRST_COLLEAGUE = "first_colleague"
    MANY_PARCELS = "many_parcels"
    MANY_PARCELS_IN_A_DAY = "many_parcels_in_a_day"
    NEW_APPROVER = "new_approver"


@dataclass
class StaffNotice:
    """It waits on the pages of everyone who can approve a colleague until one of them has seen it.
    person_id is whom it is about: they do not see it. Nor can they put it away, or anybody else
    who took part in what it says."""

    id: UUID
    kind: StaffNoticeKind
    person_id: UUID
    request_id: UUID | None
    seen_by: UUID | None
    seen_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime
    took_part: frozenset[UUID] = frozenset()

    @classmethod
    def about(
        cls, kind: StaffNoticeKind, person_id: UUID, now: datetime, request_id: UUID | None = None
    ) -> "StaffNotice":
        return cls(uuid4(), kind, person_id, request_id, None, None, 1, now, now)

    def see(self, by: UUID, expected_version: int, now: datetime) -> None:
        if self.version != expected_version:
            raise StaleVersion
        if by == self.person_id or by in self.took_part:
            raise Forbidden(
                "Somebody who had no part in this has to look at it.", code="about_yourself"
            )
        if self.seen_at is not None:
            raise Conflict("A colleague has seen this already.", code="already_seen")
        self.seen_by, self.seen_at = by, now
        self.version += 1
        self.updated_at = now
