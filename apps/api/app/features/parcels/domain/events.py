"""Facts for the outbox and the parcel's history. Ids and reason codes only, never typed text."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from app.features.parcels.domain.facts import (
    ApprovalReason,
    AttemptFailure,
    CancelReason,
    DisputeReason,
    RefusalFinding,
    RefusalReason,
    ReturnReason,
    StaffReason,
)
from app.features.parcels.domain.legs import LegClosure, LegFailure, LegStatus
from app.features.parcels.domain.quote import Service
from app.features.parcels.domain.values import DestinationKind, require_aware
from easylocker_rules import Holder
from easylocker_rules.custody import MovementKind, ParcelState


@dataclass(frozen=True)
class EventHeader:
    """`occurred_at` is when it happened in the field, `recorded_at` when the server applied it."""

    parcel_id: str
    parcel_version: int
    from_status: ParcelState | None
    to_status: ParcelState
    occurred_at: datetime
    recorded_at: datetime

    def __post_init__(self) -> None:
        require_aware(self.occurred_at)
        require_aware(self.recorded_at)


@dataclass(frozen=True, kw_only=True)
class ParcelEvent:
    header: EventHeader
    schema_version: int = 1


class EventMaker(Protocol):
    def __call__(self, *, header: EventHeader) -> ParcelEvent: ...


@dataclass(frozen=True, kw_only=True)
class ParcelBooked(ParcelEvent):
    tracking_number: str
    seller_organisation_id: str
    service: Service
    destination_kind: DestinationKind


@dataclass(frozen=True, kw_only=True)
class ParcelReady(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ParcelCancelled(ParcelEvent):
    reason: CancelReason


@dataclass(frozen=True, kw_only=True)
class ParcelRefusedBeforeDispatch(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class RecipientPhoneCorrected(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class LegAssigned(ParcelEvent):
    leg_id: str
    carrier_organisation_id: str | None
    rider_id: str | None


@dataclass(frozen=True, kw_only=True)
class LegReplaced(ParcelEvent):
    """`changed_by` is the person who reassigned the leg, or None when it failed."""

    leg_id: str
    replacement_leg_id: str
    changed_by: str | None


@dataclass(frozen=True, kw_only=True)
class LegStarted(ParcelEvent):
    leg_id: str
    rider_id: str | None


@dataclass(frozen=True, kw_only=True)
class LegRiderChanged(ParcelEvent):
    """Another rider than the assigned one took the parcel."""

    leg_id: str
    from_rider_id: str
    to_rider_id: str | None


@dataclass(frozen=True, kw_only=True)
class LegCompleted(ParcelEvent):
    leg_id: str


@dataclass(frozen=True, kw_only=True)
class LegClosed(ParcelEvent):
    leg_id: str
    status: LegStatus
    reason: LegFailure | LegClosure


@dataclass(frozen=True, kw_only=True)
class CustodyChanged(ParcelEvent):
    """Recorded for every applied movement, next to the event for the new state, if any.

    `leg_id` is the leg that moved. `names_unknown_leg` flags an event about a leg never planned.
    """

    movement: MovementKind
    handover_id: str
    leg_id: str | None
    from_holder: Holder
    to_holder: Holder
    names_unknown_leg: bool
    unconfirmed: bool
    manual: bool


@dataclass(frozen=True, kw_only=True)
class HandoverConfirmed(ParcelEvent):
    handover_id: str
    released_from: Holder


@dataclass(frozen=True, kw_only=True)
class ParcelCollected(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ParcelInTransit(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ParcelAtHub(ParcelEvent):
    location_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelOutForDelivery(ParcelEvent):
    leg_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelAtPoint(ParcelEvent):
    location_id: str
    pickup_deadline: datetime
    over_capacity: bool


@dataclass(frozen=True, kw_only=True)
class ParcelInLocker(ParcelEvent):
    location_id: str
    compartment_id: str
    pickup_deadline: datetime


@dataclass(frozen=True, kw_only=True)
class RecipientRefusedParcel(ParcelEvent):
    reason: RefusalReason


@dataclass(frozen=True, kw_only=True)
class RefusalAnswered(ParcelEvent):
    """`reason` is DENIED when the recipient says that they did not refuse, NOT_TOLD when nobody
    could ask them, and TRUE when a person found that they did."""

    in_doubt: bool
    reason: RefusalFinding


@dataclass(frozen=True, kw_only=True)
class DeliveryAttemptFailed(ParcelEvent):
    """`uses_up_a_try` is false for a visit that was not the recipient's doing, and for one that
    came right after another."""

    reason: AttemptFailure
    attempts: int
    uses_up_a_try: bool = True


@dataclass(frozen=True, kw_only=True)
class TryGivenBack(ParcelEvent):
    """A visit that used up a try never happened."""

    attempts: int


@dataclass(frozen=True, kw_only=True)
class RedeliveryAccepted(ParcelEvent):
    """The recipient refused at the door and has now agreed to another attempt."""

    consent_record_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelRedirected(ParcelEvent):
    destination_kind: DestinationKind
    consent_record_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelDelivered(ParcelEvent):
    handover_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelDisputed(ParcelEvent):
    reason: DisputeReason
    case_id: str | None


@dataclass(frozen=True, kw_only=True)
class DisputeCaseAttached(ParcelEvent):
    case_id: str


@dataclass(frozen=True, kw_only=True)
class DisputeOvertakenByReturn(ParcelEvent):
    """The parcel went back before anyone decided. The case is still open."""

    reason: DisputeReason
    case_id: str | None


@dataclass(frozen=True, kw_only=True)
class DisputeResolved(ParcelEvent):
    case_id: str


@dataclass(frozen=True, kw_only=True)
class DeadlineExtended(ParcelEvent):
    pickup_deadline: datetime


@dataclass(frozen=True, kw_only=True)
class DeadlinePaused(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class DeadlineResumed(ParcelEvent):
    pickup_deadline: datetime


@dataclass(frozen=True, kw_only=True)
class ParcelExpired(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ReturnPlanned(ParcelEvent):
    leg_id: str
    reason: ReturnReason | Literal["DISPUTE_DECIDED", "COLLECTED_AFTER_CANCEL"]
    staff_reason: StaffReason | None = None


@dataclass(frozen=True, kw_only=True)
class ParcelReturning(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ParcelReturned(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ParcelInCustody(ParcelEvent):
    first_approver_id: str
    second_approver_id: str
    reason: ApprovalReason


@dataclass(frozen=True, kw_only=True)
class ParcelDisposed(ParcelEvent):
    first_approver_id: str
    second_approver_id: str
    reason: ApprovalReason
    country: str


@dataclass(frozen=True, kw_only=True)
class ParcelSeized(ParcelEvent):
    hold_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelLost(ParcelEvent):
    claim_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelDamaged(ParcelEvent):
    claim_id: str
