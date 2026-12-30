from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Literal, Protocol
from uuid import UUID

from app.features.custody.domain.chain import AccessRecord, ChainLink
from app.features.custody.domain.correction import Correction
from app.features.custody.domain.exception import CustodyException, ExceptionKind
from app.features.custody.domain.log import ClosedGap, Entry, Held, StoredEvent, StrayEntry
from app.features.custody.domain.outcome import EventOutcome
from app.features.custody.domain.positions import KeptPosition
from easylocker_rules import AppliedHandover, CustodyEvent, CustodySettings, Decision, Grant, Holder
from easylocker_rules import Parcel as RuleParcel
from easylocker_rules.custody import LegKind


class MovementRefusedError(Exception):
    """A business rule of the parcel said no. A person must decide."""

    def __init__(self, refusal: str) -> None:
        super().__init__(refusal)
        self.refusal = refusal


class ApplyFaultError(Exception):
    """Our own code or data is at fault. The event stays unapplied and nobody is blamed."""


@dataclass(frozen=True)
class CustodyRules:
    rule: CustodySettings
    gap_alert: timedelta
    paper_max_age: timedelta
    unconfirmed_alert: timedelta
    decide_within: timedelta
    answer_locked_within: timedelta
    hear_within: timedelta
    call_rider_within: timedelta


@dataclass(frozen=True)
class DoorEvidence:
    """What the controller's own door events say about one hand-off."""

    compartment_id: str
    opened: bool
    closed: bool
    item_inside: bool | None


@dataclass(frozen=True)
class Evidence:
    """approval_id names what two people approved. A device of an earlier release names the two
    people in approver_ids instead."""

    door: DoorEvidence | None = None
    approval_id: str | None = None
    approver_ids: tuple[str, ...] = ()
    reason: str = ""
    decided_by_person: bool = False
    """Support accepts an event that was refused before."""


@dataclass(frozen=True)
class ToldVisit:
    """What a rider's phone said about one stop, and whom it speaks for. told is None from an app
    that says only why."""

    event_id: UUID
    rider_id: UUID | None
    organisation_id: UUID
    reason: str
    ended_at: datetime
    told: Mapping[str, Any] | None = field(repr=False)
    position: KeptPosition | None = field(default=None, repr=False)
    after_hand_on: bool = False
    """The rider had handed the parcel on by then, as far as two clocks can say."""


@dataclass(frozen=True)
class Refused:
    """counts is false when nobody was offering the parcel to its recipient."""

    counts: bool
    in_doubt: bool = False


class CollectorNotices(Protocol):
    """Tells the recipient of a parcel, and only them."""

    def taken_by_another(
        self, parcel_id: UUID, at: datetime, named_since_ms: int | None, *, event_id: UUID
    ) -> None: ...


class LockedParcel(Protocol):
    """One parcel, held until the transaction ends. Each command saves and records itself."""

    @property
    def holder(self) -> Holder: ...

    @property
    def booked_at(self) -> datetime: ...

    def for_rule(self) -> RuleParcel: ...

    def leg_kind(self, leg_id: str | None) -> LegKind | None: ...

    def apply(
        self,
        event: CustodyEvent,
        decision: Decision,
        *,
        device_id: UUID,
        effective_at: datetime,
        evidence: Evidence,
        cause_id: UUID,
    ) -> tuple[UUID, ...]:
        """Raises MovementRefusedError or ApplyFaultError. The caller rolls back either. Returns
        the earlier hand-offs that this one confirms: whoever hands a parcel on had it."""

    def collected_after_cancel(self, movement: str | None) -> bool:
        """Whether this is a parcel its seller cancelled while somebody was taking it in."""

    def go_on(self, case_id: UUID) -> None:
        """Support looked at goods that were put back, and the hand-over can be tried again.
        Raises MovementRefusedError."""

    def go_back(self, case_id: UUID) -> None:
        """Support sends them to the seller. Raises MovementRefusedError."""

    def confirm(self, event: CustodyEvent, decision: Decision, *, cause_id: UUID) -> None:
        """Raises ApplyFaultError."""

    def payment_claimed(self, event_id: UUID, made_at: datetime) -> None:
        """The recipient told its holder that they paid the seller. This moves nothing and
        releases nothing. made_at is the device's effective time. Harmless when it was said before
        or nothing is owed."""

    def refused(self, reason: str, event_id: UUID, visit: ToldVisit | None) -> Refused:
        """The recipient does not want it. A rider's visit is written down in any case."""

    def refusal_denied(self, case_id: UUID) -> None:
        """The recipient says that they never refused it. Raises MovementRefusedError when it was
        not refused. A parcel on its way back stays on it."""

    def refusal_stands(self, case_id: UUID) -> None:
        """A person found that it is true. Raises MovementRefusedError."""

    def refusal_withdrawn(self, case_id: UUID) -> None:
        """The recipient wants it after all. Raises MovementRefusedError."""

    def visit_failed(self, visit: ToldVisit) -> bool:
        """A rider who has the parcel, or had it, was at the door in vain. It is written down in
        any case. False when it counts for nothing: the parcel was not going to a door, or its end
        came first."""


class Parcels(Protocol):
    def lock(self, parcel_id: UUID) -> LockedParcel | None:
        """None while the server does not know the parcel."""


class Grants(Protocol):
    """The access grants. Every call joins the caller's transaction."""

    def for_event(self, grant_id: UUID, device_id: UUID, handover_id: UUID) -> Grant | None:
        """Locks the grant. None when it does not exist, or when this device never had it and the
        code was not typed online for this hand-off."""

    def consume(
        self, grant_id: UUID, device_id: UUID, handover_id: UUID, effective_at: datetime
    ) -> None:
        """For a hand-off that already happened, so it never refuses. A grant already consumed by
        this hand-off stays as it is. If the grant was replaced, its replacement is revoked."""

    def revoke_all_on(self, device_id: UUID) -> int:
        """Every live grant that was sent to this device. Harmless when repeated."""

    def reject(
        self, grant_id: UUID, device_id: UUID, sequence: int, location_id: UUID | None
    ) -> bool:
        """The device reported a wrong code under this number of its log. It counts once, and
        only for a grant the device was sent."""


class TwoPeople(Protocol):
    """Their approvals, given in two sessions of their own. Each is spent once."""

    def accepting(self, exception_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        """Raises Conflict with approval_needed or approval_expired."""

    def correcting(self, correction_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        """The same."""


class Faults(Protocol):
    def was_in_fault(self, holder: Holder, moment: datetime) -> bool:
        """Whether this is a place that should have given nothing out then."""


class HoldsOnParcels(Protocol):
    def since(self, parcel_id: UUID, giver: Holder) -> datetime | None:
        """Since when nobody should let this parcel go. None when it may."""


@dataclass(frozen=True)
class NamedHolder:
    """name is None for somebody who is not shown by name."""

    kind: str
    id: str
    name: str | None
    area: str | None = None


class HolderNames(Protocol):
    def of(self, holders: Collection[Holder]) -> Sequence[NamedHolder]:
        """One for each different holder."""


class KnownHolders(Protocol):
    def exists(self, holder: Holder) -> bool:
        """Whether there is such a rider or location. The parcel knows its own two people."""

    def has_a_phone(self, holder: Holder) -> bool:
        """False for a rider without a work phone in use, who can neither show nor record
        anything."""


class Answering(Protocol):
    """Who stands for a rider or a place, and who had a part in saying that they have a parcel."""

    def of(self, holder: Holder) -> Collection[UUID]: ...

    def tell(self, holder: Holder) -> None:
        """Once the transaction commits."""

    def agreed_to(self, correction_id: UUID) -> Collection[UUID]:
        """Who asked for the approval of this correction, and who gave it."""


class Watched(Protocol):
    def standing_still(self) -> Iterator[tuple[UUID, str]]:
        """Parcels to which nothing has happened for too long, and the state they are in."""

    def longest_in(self, status: str) -> timedelta: ...

    def moved_since(self, parcel_id: UUID, moment: datetime) -> bool: ...

    def refusal_in_doubt(self, parcel_id: UUID) -> bool:
        """Whether a person still has to find out if the recipient refused it."""

    def has_no_code(self, parcel_id: UUID) -> bool:
        """The recipient's code was locked and nobody has made another."""

    def reached_nobody(self, parcel_id: UUID) -> bool:
        """A message about the parcel, which has not ended, did not arrive, and nothing later
        did."""


@dataclass(frozen=True)
class ToCall:
    """In the order in which to call. A name or a number that nobody gave is None."""

    who: Literal["RIDER", "NAMED_PERSON", "CARRIER", "EMERGENCY"]
    name: str | None = field(repr=False)
    phone: str | None = field(repr=False)


class WatchedPeople(Protocol):
    """Riders, and what they have by the record."""

    def silent(self) -> Iterator[UUID]:
        """Riders with parcels, who were expected to hand them on by now, and whose phones were
        not heard of since."""

    def is_silent(self, person_id: UUID) -> bool: ...

    def heard_of(self, person_id: UUID) -> datetime:
        """The last sign of their phones, or the last time something they have moved."""

    def has_parcels(self, person_id: UUID, organisation_id: UUID | None = None) -> bool:
        """Of any carrier, or those they carry for this one."""

    def to_call(self, person_id: UUID) -> Sequence[ToCall]: ...


class PaperCodes(Protocol):
    def is_printed(self, code: str, handover_id: UUID, parcel_id: UUID) -> bool:
        """Whether a manifest carries this code for this parcel on this hand-off."""


class Compartments(Protocol):
    def of_controller(self, location_id: UUID) -> frozenset[str]:
        """The compartments that the controller at this location speaks for."""


class EventLog(Protocol):
    """What devices sent. Rows are added and never changed. The device's row is locked."""

    def held(self, device_id: UUID, acknowledged_through: int, entries: Sequence[Entry]) -> Held:
        """The numbers and hashes the entries name, and every number behind a gap."""

    def add(self, events: Sequence[StoredEvent]) -> None:
        """With an outcome row for each, as received."""

    def add_stray(self, stray: StrayEntry) -> bool:
        """False when the same entry is already kept."""

    def at(self, device_id: UUID, sequence: int) -> StoredEvent | None: ...

    def first_behind(self, device_id: UUID, sequence: int) -> StoredEvent | None:
        """The held event with the lowest number above this one."""

    def add_gap(self, gap: ClosedGap) -> None: ...

    def door_events(
        self, device_id: UUID, sequences: Collection[int]
    ) -> Mapping[int, tuple[str, str]]:
        """Kind and compartment of each door event among these numbers that was accepted."""


class Outcomes(Protocol):
    def of(self, event_id: UUID) -> EventOutcome: ...

    def event(self, event_id: UUID) -> StoredEvent: ...

    def save(self, outcome: EventOutcome) -> None: ...

    def lock_parcel(self, parcel_id: UUID) -> None:
        """Keeps every judgement about one parcel apart, also while the server does not know it."""

    def waiting(self, parcel_id: UUID) -> Sequence[tuple[StoredEvent, EventOutcome]]:
        """Pending events for a parcel, in the order the server received them."""

    def waited_in_vain(self, parcel_id: UUID) -> Sequence[tuple[StoredEvent, EventOutcome]]:
        """Refused as NOT_HOLDER, and nobody has decided about them. In the same order."""

    def applied_handover(self, handover_id: UUID, parcel_id: UUID) -> AppliedHandover | None:
        """The newest applied event that carries this hand-over id."""

    def applied_event(self, handover_id: UUID, parcel_id: UUID) -> EventOutcome | None:
        """The outcome of that same event."""


class Chain(Protocol):
    def add(self, link: ChainLink) -> None: ...

    def moved_since(self, parcel_id: UUID, moment: datetime) -> bool:
        """Whether a hand-off of this parcel was written down after that moment."""

    def last_certain(self, parcel_id: UUID, *, but_the_last: bool) -> datetime | None:
        """When it last changed hands by a record that both sides stand for and whose clock is
        trusted. but_the_last leaves out the newest hand-off, which may be the one in question."""

    def has_ridden(self, parcel_id: UUID, rider_id: UUID) -> bool:
        """Whether this rider ever had the parcel, by what was applied."""

    def handed_on_at(self, parcel_id: UUID, rider_id: UUID) -> datetime | None:
        """When they last gave it away."""

    def log_access(self, record: AccessRecord) -> None: ...


class Exceptions(Protocol):
    def add(self, exception: CustodyException) -> bool:
        """False when the same alert was raised before."""

    def lock(self, exception_id: UUID) -> CustodyException | None: ...

    def lock_open(self, event_id: UUID) -> CustodyException | None:
        """The unresolved one that is about this event alone."""

    def raised_since(self, parcel_id: UUID, kind: ExceptionKind, moment: datetime) -> bool:
        """Whether there was one of this kind about the parcel, resolved or not."""

    def raised_about(self, person_id: UUID, kind: ExceptionKind, moment: datetime) -> bool:
        """Whether there was one of this kind about the person, resolved or not."""

    def open_about_device(self, device_id: UUID, kind: ExceptionKind) -> CustodyException | None:
        """Locks it."""

    def open_about_parcel(self, parcel_id: UUID, kind: ExceptionKind) -> CustodyException | None:
        """Locks it."""

    def lock_reviewed_by(self, person_id: UUID) -> Sequence[CustodyException]:
        """Those that somebody took up and did not end yet."""

    def lock_gap(self, device_id: UUID, first_missing: int) -> CustodyException | None: ...

    def save(self, exception: CustodyException, expected_version: int) -> None: ...


class Corrections(Protocol):
    def add(self, correction: Correction) -> None: ...

    def lock(self, correction_id: UUID) -> Correction | None: ...

    def last_made(self, parcel_id: UUID) -> Correction | None:
        """The newest one that changed who has this parcel."""

    def save(self, correction: Correction, expected_version: int) -> None: ...


class RulesInForce(Protocol):
    def at(self, moment: datetime) -> CustodyRules: ...
