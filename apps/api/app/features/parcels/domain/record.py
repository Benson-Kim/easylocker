from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Literal

from app.features.parcels.domain.errors import BrokenRecordError
from app.features.parcels.domain.facts import (
    CancelReason,
    DisputeReason,
    DualApproval,
    RefusalReason,
)
from app.features.parcels.domain.legs import Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import Price, Service
from app.features.parcels.domain.values import (
    DeclaredContents,
    Destination,
    RecipientSnapshot,
    TrackingNumber,
)
from easylocker_rules import Holder, ParcelSize
from easylocker_rules.custody import HolderKind, ParcelState

BookedVia = Literal["PORTAL", "LINK", "USSD", "DESK", "API"]

_IN_THE_FIELD: frozenset[HolderKind] = frozenset({"RIDER", "LOCATION", "COMPARTMENT"})

HOLDERS_BY_STATE: Mapping[ParcelState, frozenset[HolderKind]] = MappingProxyType(
    {
        "BOOKED": frozenset({"SELLER"}),
        "READY": frozenset({"SELLER"}),
        "CANCELLED": frozenset({"SELLER"}),
        "RETURNED": frozenset({"SELLER"}),
        "IN_TRANSIT": frozenset({"RIDER", "LOCATION"}),
        "AT_HUB": frozenset({"LOCATION"}),
        "AT_POINT": frozenset({"LOCATION"}),
        "IN_LOCKER": frozenset({"COMPARTMENT"}),
        "OUT_FOR_DELIVERY": frozenset({"RIDER"}),
        "DISPUTED": _IN_THE_FIELD,
        "EXPIRED": _IN_THE_FIELD,
        "RETURNING": _IN_THE_FIELD,
        "DELIVERED": frozenset({"RECIPIENT"}),
        "IN_CUSTODY": frozenset({"OPERATOR"}),
        "DISPOSED": frozenset({"OPERATOR"}),
        "SEIZED": _IN_THE_FIELD | {"OPERATOR"},
        "LOST": _IN_THE_FIELD | {"SELLER", "OPERATOR"},
        "DAMAGED": _IN_THE_FIELD | {"SELLER", "OPERATOR"},
    }
)


@dataclass(frozen=True)
class UnconfirmedHandoff:
    """A release nobody on the receiving side has confirmed. `from_holder` stays liable."""

    handover_id: str
    from_holder: Holder
    to_holder: Holder
    recorded_at: datetime


@dataclass(frozen=True)
class DeliveryRecord:
    device_id: str
    from_holder: Holder
    delivered_at: datetime
    status_before: ParcelState


@dataclass(frozen=True)
class DisputedArrival:
    """An arrival nobody was told about yet, because the parcel was in dispute."""

    arrived_at: datetime
    over_capacity: bool


@dataclass(frozen=True)
class Dispute:
    reason: DisputeReason
    case_id: str | None
    opened_at: datetime
    resume_status: ParcelState
    arrival: DisputedArrival | None = None

    @property
    def deadline_stopped_at(self) -> datetime:
        return max(self.opened_at, self.arrival.arrived_at) if self.arrival else self.opened_at


@dataclass(frozen=True)
class Cancellation:
    reason: CancelReason
    note: str = field(default="", repr=False)


@dataclass(frozen=True)
class DoorRefusal:
    """The recipient said no, at the door or at the counter. Cleared by a redirect or by newer
    consent. One with a reason goes back by itself, unless a person has to find out first whether
    it is true."""

    refused_at: datetime
    reason: RefusalReason | None = None
    in_doubt: bool = False
    by_recipient: bool = False
    """They said so themselves, so nobody has to ask them whether it is true."""


@dataclass(frozen=True)
class Acceptance:
    """How the seller hands the parcel over. contents_check_required means that whoever accepts
    it has to see the contents before it is sealed. pickup_area is None only on a parcel booked
    before it was stored."""

    pickup_area: str | None = None
    drop_off_location_id: str | None = None
    contents_check_required: bool = False

    def may_be_collected_by(self, holder: Holder, destination: Destination) -> bool:
        """A parcel to be seen is handed in where the seller said, or at its destination point.
        Without a drop-off a carrier may take it, because it is seen at the destination point."""
        if not self.contents_check_required or self.drop_off_location_id is None:
            return True
        at_drop_off = holder == Holder("LOCATION", self.drop_off_location_id)
        return at_drop_off or (holder.kind == "LOCATION" and destination.is_point(holder.id))

    def may_be_redirected_to(self, destination: Destination) -> bool:
        waits_for_the_point = self.contents_check_required and self.drop_off_location_id is None
        return destination.kind == "POINT" or not waits_for_the_point

    def may_be_released_by(self, holder: Holder, destination: Destination) -> bool:
        """Without a drop-off nobody sees the contents before the destination point."""
        if not self.contents_check_required or self.drop_off_location_id is not None:
            return True
        return holder.kind == "LOCATION" and destination.is_point(holder.id)


@dataclass(frozen=True)
class ParcelRecord:
    """Everything that is stored about a parcel. Read it freely; only `Parcel` makes a new one."""

    id: str
    version: int
    tracking_number: TrackingNumber
    seller_organisation_id: str
    booked_via: BookedVia
    booked_at: datetime
    recipient: RecipientSnapshot
    size: ParcelSize
    contents: DeclaredContents
    service: Service
    price: Price
    destination: Destination
    expected_on_delivery: Money
    status: ParcelState
    holder: Holder
    route: Route
    acceptance: Acceptance = field(default_factory=Acceptance)
    unconfirmed: tuple[UnconfirmedHandoff, ...] = ()
    failed_attempts: int = 0
    uncounted_visits: int = 0
    last_visit_at: datetime | None = None
    door_refusal: DoorRefusal | None = None
    cancellation: Cancellation | None = None
    pickup_deadline: datetime | None = None
    deadline_paused: timedelta = timedelta(0)
    deadline_paused_since: datetime | None = None
    deadline_extensions: int = 0
    delivery: DeliveryRecord | None = None
    dispute: Dispute | None = None
    redirect_consent_at: datetime | None = None
    in_custody_since: datetime | None = None
    custody_approval: DualApproval | None = None
    disposal_approval: DualApproval | None = None
    returned_at: datetime | None = None

    @property
    def has_a_deadline(self) -> bool:
        waits = self.status in ("AT_POINT", "IN_LOCKER", "DISPUTED")
        return waits and self.pickup_deadline is not None

    def verify(self) -> None:
        for problem, found in self._problems():
            if found:
                raise BrokenRecordError(problem)

    def _problems(self) -> Iterator[tuple[str, bool]]:
        kinds = HOLDERS_BY_STATE.get(self.status, frozenset())
        yield (
            f"this holder cannot have a parcel that is {self.status}",
            (self.holder.kind not in kinds),
        )
        yield "the parcel is held by another party than its own", not self._holder_is_its_own()
        yield "a version starts at 1", self.version < 1
        yield (
            "the delivery does not match the state",
            ((self.status == "DELIVERED") != (self.delivery is not None)),
        )
        yield (
            "the dispute does not match the state",
            ((self.status == "DISPUTED") != (self.dispute is not None)),
        )
        yield (
            "a parcel waiting for pickup needs a deadline",
            (self.status in ("AT_POINT", "IN_LOCKER") and self.pickup_deadline is None),
        )
        yield (
            "only a parcel that waits has a deadline to pause",
            (self.deadline_paused_since is not None and not self.has_a_deadline),
        )
        yield (
            "a parcel in custody needs its start time",
            (self.status == "IN_CUSTODY" and self.in_custody_since is None),
        )
        yield "the parcel's amounts are in different currencies", self._mixes_currencies()
        yield (
            "pay on delivery is not possible at a locker",
            (self.destination.kind == "LOCKER" and not self.expected_on_delivery.is_zero),
        )

    def _holder_is_its_own(self) -> bool:
        if self.holder.kind == "SELLER":
            return self.holder.id == self.seller_organisation_id
        if self.holder.kind == "RECIPIENT":
            return self.holder.id == self.id
        return self.status != "AT_POINT" or self.destination.is_point(self.holder.id)

    def _mixes_currencies(self) -> bool:
        amounts = [self.price.platform_fee, self.expected_on_delivery]
        amounts += [line.amount for line in self.price.lines]
        amounts += [leg.price for leg in self.route.legs]
        if self.contents.declared_value is not None:
            amounts.append(self.contents.declared_value)
        return any(amount.currency != self.price.total.currency for amount in amounts)
