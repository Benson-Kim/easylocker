from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from app.features.custody.domain.log import StoredEvent, from_ms
from app.features.custody.domain.payloads import CustodyReport
from easylocker_rules import Holder
from easylocker_rules.custody import EventKind


@dataclass(frozen=True)
class ChainLink:
    """One row of a parcel's chain of custody. Rows are only ever added.

    A CORRECTIVE row is a person's decision. It names the events it settles, and its two holders
    are the same when the decision moved nothing.
    """

    id: UUID
    parcel_id: UUID
    kind: EventKind | Literal["CORRECTIVE"]
    from_holder: Holder
    to_holder: Holder
    handover_id: UUID
    occurred_at: datetime
    recorded_at: datetime
    device_event_id: UUID | None = None
    leg_id: UUID | None = None
    grant_id: UUID | None = None
    stated_at: datetime | None = None
    area: tuple[int, int] | None = field(default=None, repr=False)
    accuracy_m: int | None = None
    distance_m: int | None = None
    corrects: tuple[UUID, ...] = ()
    resolver_id: UUID | None = None
    correction_id: UUID | None = None
    taken_by: Literal["RECIPIENT", "NAMED", "OTHER"] | None = None
    id_seen: bool | None = None

    @classmethod
    def applied(
        cls, stored: StoredEvent, report: CustodyReport, effective_at: datetime, now: datetime
    ) -> "ChainLink":
        event, fields, position = report.event, report.fields, stored.entry.position
        stated = report.stated_at_ms
        return cls(
            id=uuid4(),
            parcel_id=UUID(event.parcel_id),
            kind=event.kind,
            from_holder=event.from_holder,
            to_holder=event.to_holder,
            handover_id=UUID(event.handover_id),
            occurred_at=effective_at,
            recorded_at=now,
            device_event_id=stored.id,
            leg_id=UUID(event.leg_id) if event.leg_id else None,
            grant_id=UUID(event.grant_id) if event.grant_id else None,
            stated_at=stated_time(stated),
            area=position.area if position else None,
            accuracy_m=position.accuracy_m if position else None,
            distance_m=fields["distance_to_place_m"],
            taken_by=report.taken_by.who if report.taken_by else None,
            id_seen=report.taken_by.id_seen if report.taken_by else None,
        )

    @classmethod
    def corrective(
        cls,
        parcel_id: UUID,
        from_holder: Holder,
        to_holder: Holder,
        settles: tuple[UUID, ...],
        resolver_id: UUID,
        now: datetime,
        *,
        handover_id: UUID | None = None,
        occurred_at: datetime | None = None,
        correction_id: UUID | None = None,
    ) -> "ChainLink":
        return cls(
            id=uuid4(),
            parcel_id=parcel_id,
            kind="CORRECTIVE",
            from_holder=from_holder,
            to_holder=to_holder,
            handover_id=handover_id or uuid4(),
            occurred_at=occurred_at or now,
            recorded_at=now,
            corrects=settles,
            resolver_id=resolver_id,
            correction_id=correction_id,
        )


def stated_time(stated_at_ms: int | None) -> datetime | None:
    """The time on the paper, which nobody measured. None when no calendar has it."""
    if stated_at_ms is None:
        return None
    try:
        return from_ms(stated_at_ms)
    except OverflowError:
        return None


@dataclass(frozen=True)
class AccessRecord:
    """Who opened, collected or tried what at a place."""

    actor_kind: Literal["grant", "device"]
    actor_id: UUID | None
    action: Literal["collect", "deposit", "handover", "return", "code_rejected", "tamper"]
    outcome: str
    device_event_id: UUID
    occurred_at: datetime
    location_id: UUID | None = None
    compartment_id: UUID | None = None
    parcel_id: UUID | None = None
    reason: str | None = None
