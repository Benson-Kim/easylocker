from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Literal

from app.features.parcels.domain.errors import InvalidParcelDataError
from app.features.parcels.domain.facts import DisputeReason
from app.features.parcels.domain.legs import Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import ChosenOption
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
class Dispute:
    reason: DisputeReason
    case_id: str | None
    opened_at: datetime
    resume_status: ParcelState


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
    option: ChosenOption
    destination: Destination
    expected_on_delivery: Money
    status: ParcelState
    holder: Holder
    route: Route
    unconfirmed: tuple[UnconfirmedHandoff, ...] = ()
    failed_attempts: int = 0
    pickup_deadline: datetime | None = None
    deadline_paused: timedelta = timedelta(0)
    deadline_extensions: int = 0
    delivery: DeliveryRecord | None = None
    dispute: Dispute | None = None
    redirect_consent_at: datetime | None = None
    in_custody_since: datetime | None = None
    returned_at: datetime | None = None

    def verify(self) -> None:
        allowed = HOLDERS_BY_STATE.get(self.status)
        if allowed is None or self.holder.kind not in allowed:
            raise InvalidParcelDataError(f"this holder cannot have a parcel that is {self.status}")
        if self.version < 1:
            raise InvalidParcelDataError("a version starts at 1")
        for state, detail in (("DELIVERED", self.delivery), ("DISPUTED", self.dispute)):
            if (self.status == state) != (detail is not None):
                raise InvalidParcelDataError(f"the {state} detail does not match the state")
        if self.status in ("AT_POINT", "IN_LOCKER") and self.pickup_deadline is None:
            raise InvalidParcelDataError("a parcel waiting for pickup needs a deadline")
        if self.status == "IN_CUSTODY" and self.in_custody_since is None:
            raise InvalidParcelDataError("a parcel in custody needs its start time")
        if self.expected_on_delivery.currency != self.option.total.currency:
            raise InvalidParcelDataError("the parcel's amounts are in different currencies")
        if self.destination.kind == "LOCKER" and not self.expected_on_delivery.is_zero:
            raise InvalidParcelDataError("pay on delivery is not possible at a locker")
