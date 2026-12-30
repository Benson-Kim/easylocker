from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, ValidationFailed


class ExceptionKind(str, Enum):
    NOT_HOLDER = "not_holder"
    GRANT_REUSED = "grant_reused"
    BAD_GRANT = "bad_grant"
    REVOKED_DEVICE = "revoked_device"
    DEVICE_NOT_ACTIVE = "device_not_active"
    WRONG_DEVICE = "wrong_device"
    AFTER_TERMINAL = "after_terminal"
    WRONG_STATE = "wrong_state"
    BAD_TIME = "bad_time"
    QUARANTINED = "quarantined"
    UNCONFIRMED = "unconfirmed"
    CONTENTS_UNKNOWN = "contents_unknown"
    SEQUENCE_GAP = "sequence_gap"
    MISSING_EVENTS = "missing_events"
    PUT_BACK = "put_back"
    COLLECTED_AFTER_CANCEL = "collected_after_cancel"
    CODE_LOCKED = "code_locked"
    STANDING_STILL = "standing_still"
    PHONE_ON_HOLD = "phone_on_hold"
    LEFT_WITH_PARCELS = "left_with_parcels"
    RIDER_SILENT = "rider_silent"
    RELEASED_IN_FAULT = "released_in_fault"
    MESSAGE_NOT_DELIVERED = "message_not_delivered"
    NOT_FOUND_AT_SHOP = "not_found_at_shop"
    SHOP_PROBLEM = "shop_problem"
    REFUSAL_IN_DOUBT = "refusal_in_doubt"
    RELEASED_ON_HOLD = "released_on_hold"


CONFLICTS = frozenset(
    {
        ExceptionKind.NOT_HOLDER,
        ExceptionKind.GRANT_REUSED,
        ExceptionKind.BAD_GRANT,
        ExceptionKind.REVOKED_DEVICE,
        ExceptionKind.DEVICE_NOT_ACTIVE,
        ExceptionKind.WRONG_DEVICE,
        ExceptionKind.AFTER_TERMINAL,
        ExceptionKind.WRONG_STATE,
        ExceptionKind.BAD_TIME,
    }
)
"""A refused movement, which a person may still accept. Goods that were put back go on or go back.
The others only end with a note."""

ABOUT_A_PERSON = frozenset(
    {ExceptionKind.PHONE_ON_HOLD, ExceptionKind.LEFT_WITH_PARCELS, ExceptionKind.RIDER_SILENT}
)
"""Hear them, fetch what they still have, or find out whether they are well."""

CODE_WAS_RIGHT = frozenset(
    {ExceptionKind.NOT_HOLDER, ExceptionKind.AFTER_TERMINAL, ExceptionKind.WRONG_STATE}
)
"""The rule looks at the code before it looks for any of these."""


AFTER_THE_HOLD = "AFTER_THE_HOLD"
BEFORE_THE_HOLD = "BEFORE_THE_HOLD"
"""The detail of a parcel that left us during a hold: whether that was after it had begun."""
HOLDER_OBJECTS = "HOLDER_OBJECTS"
SELLER_DID_NOT_ASK = "SELLER_DID_NOT_ASK"
"""The detail of a task about something that our staff wrote down and the other side denies."""


class ExceptionStatus(str, Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    ESCALATED = "escalated"
    RESOLVED = "resolved"


class Ruling(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    NOTED = "noted"
    RESUMED = "resumed"
    SENT_BACK = "sent_back"
    SETTLED = "settled"


@dataclass
class CustodyException:
    id: UUID
    version: int
    kind: ExceptionKind
    status: ExceptionStatus
    created_at: datetime
    updated_at: datetime
    parcel_id: UUID | None = None
    device_id: UUID | None = None
    device_event_ids: tuple[UUID, ...] = ()
    stray_event_id: UUID | None = None
    first_missing: int | None = None
    last_missing: int | None = None
    detail: str | None = None
    reviewer_id: UUID | None = None
    ruling: Ruling | None = None
    resolution: str | None = field(default=None, repr=False)
    resolved_by: UUID | None = None
    resolved_at: datetime | None = None
    due_at: datetime | None = None
    person_id: UUID | None = None

    @classmethod
    def open(cls, kind: ExceptionKind, now: datetime, **about: Any) -> "CustodyException":
        return cls(uuid4(), 1, kind, ExceptionStatus.OPEN, now, now, **about)

    def review(self, reviewer_id: UUID, now: datetime) -> None:
        self._require_unresolved()
        if self.status is not ExceptionStatus.OPEN:
            raise Conflict("Someone is already looking at this.", code="exception_status")
        self.status = ExceptionStatus.IN_REVIEW
        self.reviewer_id = reviewer_id
        self._saved(now)

    def put_down(self, now: datetime) -> None:
        """Whoever looked at it does not work here any more, so somebody else can take it up."""
        if self.status is not ExceptionStatus.IN_REVIEW:
            raise Conflict("Nobody is looking at this.", code="exception_status")
        self.status = ExceptionStatus.OPEN
        self.reviewer_id = None
        self._saved(now)

    def escalate(self, now: datetime) -> None:
        self._require_unresolved()
        if self.status is ExceptionStatus.ESCALATED:
            raise Conflict("This is already escalated.", code="exception_status")
        self.status = ExceptionStatus.ESCALATED
        self._saved(now)

    def resolve(self, ruling: Ruling, resolution: str, person: UUID, now: datetime) -> None:
        self._require_unresolved()
        if ruling not in _ways_to_end(self.kind):
            raise ValidationFailed(
                "This kind of exception cannot end that way.", code="ruling_does_not_fit"
            )
        if self.kind is ExceptionKind.SEQUENCE_GAP:
            raise Conflict("Close the gap instead.", code="close_the_gap")
        self._end(ruling, resolution, person, now)

    @property
    def is_objection(self) -> bool:
        """It names what our staff wrote down, and no event of a device."""
        return self.detail in (HOLDER_OBJECTS, SELLER_DID_NOT_ASK)

    def is_neglected(self, now: datetime) -> bool:
        return (
            self.status is ExceptionStatus.OPEN and self.due_at is not None and self.due_at <= now
        )

    def is_about(self, detail: str, now: datetime) -> None:
        """More was heard since it was opened."""
        self._require_unresolved()
        self.detail = detail
        self._saved(now)

    def settle_itself(self, now: datetime) -> None:
        """What was missing has come, or what stood still has moved, so nobody has to decide."""
        self._require_unresolved()
        self._end(Ruling.SETTLED, "Nothing is left to decide.", None, now)

    def gap_closed(self, resolution: str, person: UUID, now: datetime) -> None:
        self._require_unresolved()
        self._end(Ruling.NOTED, resolution, person, now)

    def snapshot(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "status": self.status.value,
            "ruling": self.ruling.value if self.ruling else None,
            "parcel_id": str(self.parcel_id) if self.parcel_id else None,
            "device_id": str(self.device_id) if self.device_id else None,
        }

    def _end(self, ruling: Ruling, resolution: str, person: UUID | None, now: datetime) -> None:
        self.status = ExceptionStatus.RESOLVED
        self.ruling, self.resolution = ruling, resolution
        self.resolved_by, self.resolved_at = person, now
        self._saved(now)

    def _require_unresolved(self) -> None:
        if self.status is ExceptionStatus.RESOLVED:
            raise Conflict("This is already resolved.", code="exception_resolved")

    def _saved(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now


def _ways_to_end(kind: ExceptionKind) -> tuple[Ruling, ...]:
    if kind in CONFLICTS:
        return Ruling.ACCEPTED, Ruling.REJECTED
    if kind in (ExceptionKind.PUT_BACK, ExceptionKind.REFUSAL_IN_DOUBT):
        return Ruling.RESUMED, Ruling.SENT_BACK
    return (Ruling.NOTED,)
