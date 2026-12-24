"""Facts for the outbox and the parcel's history. They carry ids, never names or phone numbers."""

from dataclasses import dataclass
from datetime import datetime

from app.features.parcels.domain.facts import AttemptFailure, DisputeReason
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
    reason: str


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
class LegFailed(ParcelEvent):
    leg_id: str
    replacement_leg_id: str
    reason: str


@dataclass(frozen=True, kw_only=True)
class CustodyChanged(ParcelEvent):
    """Recorded for every applied movement, next to the event for the new state, if any."""

    movement: MovementKind
    handover_id: str
    leg_id: str | None
    from_holder: Holder
    to_holder: Holder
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
class DeliveryAttemptFailed(ParcelEvent):
    reason: AttemptFailure
    attempts: int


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
class DisputeResolved(ParcelEvent):
    case_id: str


@dataclass(frozen=True, kw_only=True)
class DeadlineExtended(ParcelEvent):
    pickup_deadline: datetime


@dataclass(frozen=True, kw_only=True)
class ParcelExpired(ParcelEvent):
    pass


@dataclass(frozen=True, kw_only=True)
class ReturnPlanned(ParcelEvent):
    leg_id: str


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
    reason: str


@dataclass(frozen=True, kw_only=True)
class ParcelDisposed(ParcelEvent):
    first_approver_id: str
    second_approver_id: str
    reason: str
    country: str


@dataclass(frozen=True, kw_only=True)
class ParcelLost(ParcelEvent):
    claim_id: str


@dataclass(frozen=True, kw_only=True)
class ParcelDamaged(ParcelEvent):
    claim_id: str
