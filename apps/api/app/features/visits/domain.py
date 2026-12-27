from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from math import asin, cos, radians, sin, sqrt
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, StaleVersion, ValidationFailed
from easylocker_rules import VisitFacts, VisitJudgement

EARTH_M = 6_371_000
LONGEST_STOP = timedelta(days=1)
HANDED_ON = "HANDED_ON"


class Tries(str, Enum):
    """What the visit did to the recipient's tries. The parcel decides it, never this feature."""

    USED = "USED"
    KEPT = "KEPT"
    SAME_VISIT = "SAME_VISIT"
    NOT_COUNTED = "NOT_COUNTED"
    GIVEN_BACK = "GIVEN_BACK"


class Pay(str, Enum):
    """Whether the rider is owed for it. How much is never said here."""

    DUE = "DUE"
    NOT_DUE = "NOT_DUE"
    LOOK = "LOOK"
    WITH_ANOTHER = "WITH_ANOTHER"


PAY_BY_PART: Mapping[str, Pay] = {"DONE": Pay.DUE, "NOT_DONE": Pay.NOT_DUE, "UNCLEAR": Pay.LOOK}


@dataclass(frozen=True)
class Place:
    latitude: float
    longitude: float


def metres_between(one: Place, other: Place) -> int:
    up, across = radians(other.latitude - one.latitude), radians(other.longitude - one.longitude)
    flat = cos(radians(one.latitude)) * cos(radians(other.latitude))
    part = sin(up / 2) ** 2 + flat * sin(across / 2) ** 2
    return round(2 * EARTH_M * asin(min(1.0, sqrt(part))))


@dataclass(frozen=True)
class Whose:
    parcel_id: UUID
    seller_organisation_id: UUID
    rider_id: UUID
    carrier_organisation_id: UUID


@dataclass(frozen=True)
class Stop:
    """What the phone told of one stop. An app of the last release tells only the reason."""

    reason: str
    ended_at: datetime
    visit_id: UUID | None = None
    arrived_at: datetime | None = None
    left_because: str | None = None
    facts: VisitFacts | None = None
    calls: tuple[Mapping[str, Any], ...] = ()
    evidence: tuple[Mapping[str, Any], ...] = ()

    @property
    def believable_arrival(self) -> datetime | None:
        """Both times are the phone's. One that cannot be true is left out and holds up nothing."""
        arrived = self.arrived_at
        if arrived is None or not self.ended_at - LONGEST_STOP <= arrived <= self.ended_at:
            return None
        return arrived


@dataclass
class Visit:
    id: UUID
    device_event_id: UUID
    whose: Whose
    stop: Stop
    tries: Tries
    pay: Pay
    missing: tuple[str, ...]
    version: int
    created_at: datetime
    updated_at: datetime
    decided_by: UUID | None = None
    decided_at: datetime | None = None
    decided_because: str | None = field(default=None, repr=False)

    @classmethod
    def judged(
        cls,
        device_event_id: UUID,
        whose: Whose,
        stop: Stop,
        tries: Tries,
        judged: VisitJudgement,
        now: datetime,
    ) -> "Visit":
        return cls(
            id=uuid4(),
            device_event_id=device_event_id,
            whose=whose,
            stop=stop,
            tries=tries,
            pay=PAY_BY_PART[judged.part],
            missing=judged.missing,
            version=1,
            created_at=now,
            updated_at=now,
        )

    def was_after_hand_on(self) -> None:
        """Somebody else had the parcel by then, unless one of the two clocks was wrong."""
        self.missing = (*self.missing, HANDED_ON)
        if self.pay is Pay.DUE:
            self.pay = Pay.LOOK

    def is_paid_with_another(self) -> None:
        """One evening is paid once. What was not due stays so."""
        if self.pay is not Pay.NOT_DUE:
            self.pay = Pay.WITH_ANOTHER

    def decide(
        self,
        version: int,
        *,
        is_due: bool,
        was_there: bool,
        reason: str,
        by: UUID,
        is_paid_with_another: bool,
        now: datetime,
    ) -> bool:
        """What a person found out. Returns whether the recipient gets a try back, because nobody
        was at their door."""
        if by == self.whose.rider_id:
            raise Forbidden("Somebody else decides about your own visit.", code="not_for_yourself")
        if version != self.version:
            raise StaleVersion
        if is_due and not was_there:
            raise ValidationFailed("A visit that nobody made is not paid.", code="nobody_was_there")
        if self.tries is Tries.GIVEN_BACK:
            raise Conflict("The try was given back already.", code="already_given_back")
        gives_back = not was_there and self.tries is Tries.USED
        self.tries = Tries.GIVEN_BACK if gives_back else self.tries
        self.pay = Pay.NOT_DUE
        if is_due:
            self.pay = Pay.WITH_ANOTHER if is_paid_with_another else Pay.DUE
        self.decided_by, self.decided_at, self.decided_because = by, now, reason
        self.version += 1
        self.updated_at = now
        return gives_back

    def snapshot(self) -> dict[str, Any]:
        """For the audit trail, without what somebody typed."""
        return {
            "parcel_id": str(self.whose.parcel_id),
            "reason": self.stop.reason,
            "tries": self.tries.value,
            "pay": self.pay.value,
        }
