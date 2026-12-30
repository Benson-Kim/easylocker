from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion


class Because(str, Enum):
    MISTYPED = "mistyped"
    PHONE_LOST = "phone_lost"
    NEW_NUMBER = "new_number"


class ChangeStatus(str, Enum):
    WRITTEN = "written"
    WAITING = "waiting"
    OBJECTED = "objected"
    DONE = "done"
    WITHDRAWN = "withdrawn"
    OVERTAKEN = "overtaken"


class Side(str, Enum):
    RECIPIENT = "recipient"
    SELLER = "seller"
    STAFF = "staff"


OPEN = frozenset({ChangeStatus.WRITTEN, ChangeStatus.WAITING, ChangeStatus.OBJECTED})
NO_CODE_MEANWHILE = frozenset({ChangeStatus.WAITING, ChangeStatus.OBJECTED})
"""The number a parcel has is in doubt, so no code opens it and none is sent."""


@dataclass
class NumberChange:
    """Another phone for the recipient of a parcel that has left its seller. The code goes to
    whoever has the phone, so nobody decides this alone: the seller says yes, two people of the
    staff agree, the phone it had until now is told, and it takes a while."""

    id: UUID
    parcel_id: UUID
    seller_id: UUID
    from_phone: str = field(repr=False)
    to_phone: str = field(repr=False)
    because: Because
    evidence: str = field(repr=False)
    written_by: UUID
    by_seller: bool
    status: ChangeStatus
    created_at: datetime
    updated_at: datetime
    version: int = 1
    seller_agreed_by: UUID | None = None
    seller_agreed_at: datetime | None = None
    first_person: UUID | None = None
    second_person: UUID | None = None
    started_at: datetime | None = None
    takes_effect_at: datetime | None = None
    objected_by: Side | None = None
    objected_at: datetime | None = None
    decided_by: UUID | None = None
    decided_at: datetime | None = None
    note: str | None = field(default=None, repr=False)
    ended_at: datetime | None = None
    alone: bool = False
    late_at: datetime | None = None

    @classmethod
    def write(
        cls,
        parcel_id: UUID,
        seller_id: UUID,
        from_phone: str,
        to_phone: str,
        because: Because,
        evidence: str,
        by: UUID,
        now: datetime,
        *,
        by_seller: bool,
    ) -> "NumberChange":
        if from_phone == to_phone:
            raise Conflict("The parcel has this number already.", code="number_is_right")
        change = cls(
            uuid4(),
            parcel_id,
            seller_id,
            from_phone,
            to_phone,
            because,
            evidence,
            by,
            by_seller,
            ChangeStatus.WRITTEN,
            now,
            now,
        )
        if by_seller:
            change.seller_agreed_by, change.seller_agreed_at = by, now
        return change

    @classmethod
    def corrected_alone(
        cls,
        parcel_id: UUID,
        seller_id: UUID,
        from_phone: str,
        to_phone: str,
        by: UUID,
        now: datetime,
    ) -> "NumberChange":
        """The seller has the parcel and typed the number wrong, so it is done at once. It is kept
        because a record of a rider without network can still say that the parcel had left."""
        reason = Because.MISTYPED
        change = cls.write(
            parcel_id, seller_id, from_phone, to_phone, reason, "", by, now, by_seller=True
        )
        change.alone, change.status, change.ended_at = True, ChangeStatus.DONE, now
        return change

    def was_late(self, from_phone: str, now: datetime) -> None:
        """The parcel had left its seller by then. It becomes a change like any other, and no code
        opens the parcel until our staff have looked."""
        if not self.alone or self.status is not ChangeStatus.DONE or self.started_at is not None:
            raise Conflict("The seller did not do this alone.", code="change_moved_on")
        self.from_phone, self.late_at = from_phone, now
        self.status, self.ended_at = ChangeStatus.WRITTEN, None
        self._touch(now)

    @property
    def stops_codes(self) -> bool:
        return self.status in NO_CODE_MEANWHILE or (
            self.status is ChangeStatus.WRITTEN and self.late_at is not None
        )

    @property
    def is_open(self) -> bool:
        return self.status in OPEN

    @property
    def people(self) -> frozenset[UUID]:
        """Who had a part in it on our side."""
        ours = () if self.by_seller else (self.written_by,)
        both = (self.first_person, self.second_person)
        return frozenset(one for one in (*ours, *both) if one is not None)

    def require_version(self, expected: int) -> None:
        if self.version != expected:
            raise StaleVersion

    def seller_agrees(self, by: UUID, now: datetime) -> None:
        self._require(ChangeStatus.WRITTEN)
        if self.seller_agreed_at is not None:
            raise Conflict("The seller said yes already.", code="seller_agreed_already")
        self.seller_agreed_by, self.seller_agreed_at = by, now
        self._touch(now)

    def require_ready_to_start(self) -> None:
        self._require(ChangeStatus.WRITTEN)
        if self.seller_agreed_at is None:
            raise Conflict(
                "The seller has to say yes in their own account first.", code="seller_must_agree"
            )

    def start(self, people: tuple[UUID, UUID], takes_effect_at: datetime, now: datetime) -> None:
        self.require_ready_to_start()
        self.first_person, self.second_person = people
        self.started_at, self.takes_effect_at = now, takes_effect_at
        self.status = ChangeStatus.WAITING
        self._touch(now)

    def object(self, side: Side, note: str | None, now: datetime) -> None:
        """One is enough to stop it. What nobody has started yet ends here."""
        self._require(ChangeStatus.WRITTEN, ChangeStatus.WAITING)
        self.objected_by, self.objected_at, self.note = side, now, note
        if self.status is ChangeStatus.WRITTEN:
            self._end(ChangeStatus.WITHDRAWN, now)
            return
        self.status = ChangeStatus.OBJECTED
        self._touch(now)

    def decide(self, by: UUID, note: str, now: datetime, *, stands: bool) -> None:
        self._require(ChangeStatus.OBJECTED)
        if by in self.people:
            raise Forbidden(
                "Somebody who had no part in it has to decide.", code="third_person_needed"
            )
        self.decided_by, self.decided_at, self.note = by, now, note
        if not stands:
            self._end(ChangeStatus.WITHDRAWN, now)
            return
        self.status = ChangeStatus.WAITING
        self._touch(now)

    def is_due(self, now: datetime) -> bool:
        return (
            self.status is ChangeStatus.WAITING
            and self.takes_effect_at is not None
            and self.takes_effect_at <= now
        )

    def take_effect(self, now: datetime) -> None:
        if not self.is_due(now):
            raise Conflict("It is not time for this yet.", code="change_not_due")
        self._end(ChangeStatus.DONE, now)

    def overtake(self, now: datetime) -> None:
        """The parcel ended or goes back, so nobody needs another number for it."""
        self._require(*OPEN)
        self._end(ChangeStatus.OVERTAKEN, now)

    def snapshot(self) -> dict[str, Any]:
        """For the audit trail. It names no phone."""
        return {
            "parcel_id": str(self.parcel_id),
            "status": self.status.value,
            "because": self.because.value,
            "by_seller": self.by_seller,
            "objected_by": self.objected_by.value if self.objected_by else None,
            "takes_effect_at": self.takes_effect_at.isoformat() if self.takes_effect_at else None,
        }

    def _require(self, *allowed: ChangeStatus) -> None:
        if self.status not in allowed:
            raise Conflict(
                f"This change is {self.status.value} by now. Look again.", code="change_moved_on"
            )

    def _end(self, status: ChangeStatus, now: datetime) -> None:
        self.status, self.ended_at = status, now
        self._touch(now)

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
