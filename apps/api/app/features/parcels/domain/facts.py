"""What the aggregate is told by other features. It never looks any of this up."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from app.features.parcels.domain.errors import (
    CustodyMismatchError,
    DoorEvidenceError,
    InvalidParcelDataError,
    PaymentOutstandingError,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import LegPlan
from app.features.parcels.domain.values import Destination, require_aware, require_text
from easylocker_rules import CustodyEvent, Decision, ParcelSize
from easylocker_rules.custody import MovementKind

PayOnDeliveryStatus = Literal["EXPECTED", "CLAIMED_PAID", "CONFIRMED", "DISPUTED", "WAIVED"]
AttemptFailure = Literal["NOT_FOUND", "NOT_ANSWERING", "REFUSED", "UNSAFE", "CLOSED"]
DisputeReason = Literal["WRONG", "EMPTY", "DAMAGED", "PUT_BACK"]
ClaimKind = Literal["LOST", "DAMAGED"]


def _require_not_negative(duration: timedelta) -> None:
    if duration < timedelta(0):
        raise InvalidParcelDataError("a duration cannot be negative")


@dataclass(frozen=True)
class FeeSettlement:
    """The platform fee as provider-confirmed PAID, or as taken from the seller's fee balance."""

    source: Literal["PAYMENT", "FEE_BALANCE"]
    reference: str
    amount: Money

    def __post_init__(self) -> None:
        require_text(self.reference, "a settlement reference")


@dataclass(frozen=True)
class PaymentFacts:
    platform_fee_settled: bool
    release_fee_outstanding: bool
    pay_on_delivery: PayOnDeliveryStatus | None

    def require_collectable(self) -> None:
        if not self.platform_fee_settled:
            raise PaymentOutstandingError("platform fee")

    def require_releasable(self, expected_on_delivery: Money) -> None:
        self.require_collectable()
        if self.release_fee_outstanding:
            raise PaymentOutstandingError("release fee")
        if not expected_on_delivery.is_zero and self.pay_on_delivery not in (
            "CONFIRMED",
            "WAIVED",
        ):
            raise PaymentOutstandingError("pay on delivery")


@dataclass(frozen=True)
class Arrival:
    pickup_deadline: datetime
    capacity_reserved: bool

    def __post_init__(self) -> None:
        require_aware(self.pickup_deadline)


@dataclass(frozen=True)
class DoorReport:
    """The controller's door events for one compartment, around the hand-off."""

    location_id: str
    compartment_id: str
    reserved_for_parcel: bool
    opened: bool
    closed: bool
    item_inside: bool | None

    def require_deposit_into(self, compartment_id: str) -> None:
        self._require_compartment(compartment_id)
        if not self.reserved_for_parcel:
            raise DoorEvidenceError("the compartment is not reserved for this parcel")
        if not (self.opened and self.closed) or self.item_inside is False:
            raise DoorEvidenceError("the door events do not show a completed deposit")

    def require_put_back_into(self, compartment_id: str) -> None:
        self._require_compartment(compartment_id)
        if not self.closed or self.item_inside is not True:
            raise DoorEvidenceError("the door is not closed with the item reported inside")

    def _require_compartment(self, compartment_id: str) -> None:
        if self.compartment_id != compartment_id:
            raise DoorEvidenceError("the door events are about another compartment")


@dataclass(frozen=True)
class DualApproval:
    first_approver_id: str
    second_approver_id: str
    reason: str

    def __post_init__(self) -> None:
        for value in (self.first_approver_id, self.second_approver_id, self.reason):
            require_text(value, "an approver or the reason")
        if self.first_approver_id == self.second_approver_id:
            raise InvalidParcelDataError("two different people must approve")


@dataclass(frozen=True)
class CustodyFacts:
    payments: PaymentFacts
    arrival: Arrival | None = None
    door: DoorReport | None = None
    approval: DualApproval | None = None


@dataclass(frozen=True)
class AcceptedCustody:
    """A custody event the shared rule decided to apply.

    `effective_at` is the rule's `effective_time_ms`, which an applied event always has.
    """

    event: CustodyEvent
    decision: Decision
    device_id: str
    effective_at: datetime

    def __post_init__(self) -> None:
        if self.decision.outcome != "APPLY" or self.decision.movement is None:
            raise CustodyMismatchError("the custody rule did not accept this event")
        require_text(self.device_id, "a device id")
        require_aware(self.effective_at)

    @property
    def movement(self) -> MovementKind:
        assert self.decision.movement is not None  # noqa: S101
        return self.decision.movement

    @property
    def is_unconfirmed(self) -> bool:
        return "UNCONFIRMED" in self.decision.flags


@dataclass(frozen=True)
class ConfirmedPair:
    """The second half of a hand-off that is already applied."""

    event: CustodyEvent
    decision: Decision

    def __post_init__(self) -> None:
        if self.decision.outcome != "DUPLICATE" or "CONFIRMS_PAIR" not in self.decision.flags:
            raise CustodyMismatchError("the custody rule did not confirm a hand-off")


@dataclass(frozen=True)
class RecipientConsent:
    record_id: str
    given_at: datetime

    def __post_init__(self) -> None:
        require_text(self.record_id, "a consent record")
        require_aware(self.given_at)


@dataclass(frozen=True)
class RedirectOffer:
    destination: Destination
    final_leg: LegPlan
    size_limit: ParcelSize
    has_capacity: bool

    def __post_init__(self) -> None:
        if self.final_leg.to_place != self.destination.place:
            raise InvalidParcelDataError("the new final leg does not end at the new destination")


@dataclass(frozen=True)
class ExpiryCheck:
    """`paused_for` is all the time the location could not serve since the deadline was set."""

    paused_for: timedelta
    handover_grace: timedelta
    handover_started_at: datetime | None = None

    def __post_init__(self) -> None:
        _require_not_negative(self.paused_for)
        _require_not_negative(self.handover_grace)
        if self.handover_started_at is not None:
            require_aware(self.handover_started_at)

    def handover_in_progress(self, now: datetime) -> bool:
        started = self.handover_started_at
        return started is not None and now < started + self.handover_grace


@dataclass(frozen=True)
class ExtensionTerms:
    max_extensions: int
    has_space: bool


@dataclass(frozen=True)
class DisposalRule:
    country: str
    storage_period: timedelta

    def __post_init__(self) -> None:
        require_text(self.country, "a country")
        _require_not_negative(self.storage_period)


@dataclass(frozen=True)
class ApprovedClaim:
    claim_id: str
    kind: ClaimKind

    def __post_init__(self) -> None:
        require_text(self.claim_id, "a claim id")
