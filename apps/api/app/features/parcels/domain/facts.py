"""What the aggregate is told by other features. It never looks any of this up."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal

from app.features.parcels.domain.errors import (
    DecisionMismatchError,
    DoorEvidenceError,
    InvalidParcelDataError,
    PaymentOutstandingError,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import LegPlan
from app.features.parcels.domain.values import (
    Destination,
    require_aware,
    require_member,
    require_text,
)
from easylocker_rules import CustodyEvent, Decision, ParcelSize
from easylocker_rules.custody import MovementKind

PayOnDeliveryStatus = Literal["EXPECTED", "CLAIMED_PAID", "CONFIRMED", "DISPUTED", "WAIVED"]
RefusalReason = Literal["NOT_ORDERED", "DAMAGED", "CHANGED_MIND", "NOT_SAID"]
"""Why a recipient does not take a parcel that they were shown. NOT_SAID as well when an earlier app
could not say it."""
RefusalFinding = Literal["DENIED", "NOT_TOLD", "TRUE"]
AttemptFailure = Literal[
    "NOT_FOUND",
    "NOT_ANSWERING",
    "UNSAFE",
    "CLOSED",
    "PAYMENT_NOT_ANSWERED",
    "LEFT_EARLY",
]
ReportedProblem = Literal["WRONG", "EMPTY", "DAMAGED"]
DisputeReason = ReportedProblem | Literal["PUT_BACK"]
CancelReason = Literal["CHANGED_MIND", "BOOKED_BY_MISTAKE", "NOT_PAID", "SOLD_ELSEWHERE", "OTHER"]
ApprovalReason = Literal["UNCLAIMED", "SELLER_UNREACHABLE", "RETURN_FAILED", "OTHER"]
ReturnReason = Literal[
    "ATTEMPTS_EXHAUSTED",
    "DESTINATION_UNAVAILABLE",
    "REFUSED_BY_RECIPIENT",
    "UNCLAIMED",
    "REPLANNED",
    "RECLAIMED_BY_SELLER",
    "NOT_DELIVERABLE",
]
StaffReason = Literal["SELLER_ASKED", "SELLER_NOT_REACHED", "PLACE_CLOSES", "NOT_DELIVERABLE"]
"""Why our own staff send a parcel back. The grounds still come from the parcel."""
ClaimKind = Literal["LOST", "DAMAGED"]


def _require_not_negative(duration: timedelta) -> None:
    if duration < timedelta(0):
        raise InvalidParcelDataError("a duration cannot be negative")


@dataclass(frozen=True)
class HoldStanding:
    """owes_time: a hold is over, and what waited then was not given the time back yet."""

    on_hold: bool = False
    owes_time: bool = False


MOVES = HoldStanding()


@dataclass(frozen=True)
class FeeSettlement:
    """The platform fee as provider-confirmed PAID, or as taken from the seller's fee balance."""

    source: Literal["PAYMENT", "FEE_BALANCE"]
    reference: str
    amount: Money

    def __post_init__(self) -> None:
        if self.source not in ("PAYMENT", "FEE_BALANCE"):
            raise InvalidParcelDataError("a settlement source is not one of the known names")
        require_text(self.reference, "a settlement reference")


@dataclass(frozen=True)
class PaymentFacts:
    platform_fee_settled: bool
    release_fee_outstanding: bool
    pay_on_delivery: PayOnDeliveryStatus | None
    answer_overdue: bool = False
    """The recipient says they paid, was told to wait, and the seller has not answered."""
    claimed_before: bool = False
    """The recipient once said that they paid, whatever the seller answered."""

    def __post_init__(self) -> None:
        if self.pay_on_delivery is not None:
            require_member(self.pay_on_delivery, PayOnDeliveryStatus, "a pay-on-delivery status")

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
            raise DecisionMismatchError("the door events are about another compartment")


@dataclass(frozen=True)
class DualApproval:
    first_approver_id: str
    second_approver_id: str
    reason: ApprovalReason
    note: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        for value in (self.first_approver_id, self.second_approver_id):
            require_text(value, "an approver")
        require_member(self.reason, ApprovalReason, "an approval reason")
        if self.first_approver_id == self.second_approver_id:
            raise InvalidParcelDataError("two different people must approve")


@dataclass(frozen=True)
class CustodyFacts:
    payments: PaymentFacts
    arrival: Arrival | None = None
    door: DoorReport | None = None
    approval: DualApproval | None = None
    decided_by_person: bool = False
    """Support looked at a refused event and accepts it, with a reason. What nobody saw then is
    no longer a ground to refuse: the parcel has moved."""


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
            raise DecisionMismatchError("the custody rule did not accept this event")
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
            raise DecisionMismatchError("the custody rule did not confirm a hand-off")


@dataclass(frozen=True)
class VisitRules:
    """`attempt_limit` is how many failed visits use up the recipient's tries. Visits less than
    `between` apart are one visit, so nobody uses them up from one doorstep."""

    attempt_limit: int
    between: timedelta
    left_early_counts: bool = False

    def __post_init__(self) -> None:
        if self.attempt_limit < 1:
            raise InvalidParcelDataError("an attempt limit starts at 1")
        _require_not_negative(self.between)


@dataclass(frozen=True)
class FailedVisit:
    """`paid_by_word` says that the recipient told us before that they paid. `with_another` says
    that another visit is near this one, whichever of them the server heard of first."""

    reason: AttemptFailure
    at: datetime
    paid_by_word: bool = False
    with_another: bool = False

    def __post_init__(self) -> None:
        require_member(self.reason, AttemptFailure, "a failed-attempt reason")
        require_aware(self.at)

    def uses_up_a_try(self, *, left_early_counts: bool) -> bool:
        """Not when it was unsafe to go there, and not when the recipient paid and the seller kept
        them waiting. A rider who says that without any claim is not believed. LEFT_EARLY is a
        rider who did not wait: rain, the next parcel, no time."""
        if self.reason == "PAYMENT_NOT_ANSWERED":
            return not self.paid_by_word
        if self.reason == "LEFT_EARLY":
            return left_early_counts
        return self.reason != "UNSAFE"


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
    """`paused_for` is all the time the location could not serve since the parcel arrived there.
    `answer_awaited` says that the recipient cannot collect because somebody else has to act first:
    the seller about a payment, or support about a locked code.

    Time inside a dispute counts too: resolving the dispute leaves it out of its own extension.
    """

    paused_for: timedelta
    handover_grace: timedelta
    handover_started_at: datetime | None = None
    answer_awaited: bool = False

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
    max_length: timedelta
    has_space: bool
    paused_for: timedelta

    def __post_init__(self) -> None:
        _require_not_negative(self.paused_for)


@dataclass(frozen=True)
class Resumption:
    """What it takes to go on after a dispute.

    `paused_while_held` is the part of `paused_for` that fell inside the dispute.
    `final_leg` is needed when the parcel is on its way with no leg left to travel.
    """

    paused_while_held: timedelta = timedelta(0)
    final_leg: LegPlan | None = None

    def __post_init__(self) -> None:
        _require_not_negative(self.paused_while_held)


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
        require_member(self.kind, ClaimKind, "a claim kind")
