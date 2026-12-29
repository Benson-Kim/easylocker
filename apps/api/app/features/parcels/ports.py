from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from app.features.parcels.domain.address import Address
from app.features.parcels.domain.collection_address import CollectionAddress
from app.features.parcels.domain.events import ParcelEvent
from app.features.parcels.domain.facts import (
    Arrival,
    CustodyFacts,
    PaymentFacts,
    PayOnDeliveryStatus,
    RefusalReason,
    StaffReason,
    VisitRules,
)
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import ChosenOption, LegPlan, Licensee
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.saved_recipient import SavedRecipient
from app.features.parcels.domain.sealed_goods import NAMES, SealedGoods
from app.features.parcels.domain.seller_limits import SellerRecord
from app.features.parcels.domain.values import Destination, DestinationKind, TrackingNumber
from app.shared.scope import Scope
from app.shared.secret import Secret
from easylocker_rules import CustodyEvent, Holder, ParcelSize


class TrackingNumberTakenError(Exception):
    pass


class QuoteAlreadyBookedError(Exception):
    pass


class PhoneAlreadySavedError(Exception):
    pass


class OtherDestinationError(Exception):
    """The quote is for another place than the booking names."""


class OtherPickupAreaError(Exception):
    """The quote starts in another area than the seller's collection address."""

    def __init__(self, quoted_area: str) -> None:
        super().__init__()
        self.quoted_area = quoted_area


class ReturnNotPricedError(Exception):
    """No rate card has a price for the way back."""


class PlaceClosedError(Exception):
    """The location takes no new parcels."""


class ParcelRepository(Protocol):
    """Remembers the version it loaded, and refuses to save over a newer one."""

    def get_owned(self, scope: Scope, parcel_id: UUID) -> Parcel | None:
        """Locks the row. None when the parcel is outside the scope, as if it did not exist."""

    def get_for_custody(self, parcel_id: UUID) -> Parcel | None:
        """Locks the row. For the custody applier and jobs only, which act for no organisation."""

    def is_owned(self, scope: Scope, parcel_id: UUID) -> bool:
        """Takes no lock."""

    def concerning(self, holder: Holder, after: UUID | None, limit: int) -> list[ParcelRecord]:
        """Parcels that have not ended and that this rider or location has, is to carry next or
        is the destination of, in the order of their ids. Takes no lock."""

    def hold_bookings_of(self, seller_id: UUID) -> None:
        """Until the transaction ends nobody else books for this seller, so that a count of
        their parcels stays true. Take it before any location is locked."""

    def booked_since(self, seller_id: UUID, moment: datetime) -> int:
        """Leaves out the cancelled ones."""

    def handed_over(self, seller_id: UUID, *, up_to: int) -> int:
        """How many the seller has ever let go of. Stops counting at up_to."""

    def add(self, parcel: Parcel) -> None:
        """Raises `TrackingNumberTakenError` or `QuoteAlreadyBookedError`."""

    def save(self, parcel: Parcel) -> None:
        """Stores `parcel.version`, which may be several commands past the loaded one."""


class ParcelHistory(Protocol):
    def append(self, events: Collection[ParcelEvent], *, cause_id: UUID | None = None) -> None:
        """In the order given. The rows can never be changed or removed."""


class Addresses(Protocol):
    def add(self, address: Address, now: datetime) -> None: ...

    def is_owned(self, scope: Scope, address_id: UUID) -> bool: ...

    def get_owned(self, scope: Scope, address_id: UUID) -> Address | None: ...


class CollectionAddresses(Protocol):
    def of(self, seller_id: UUID) -> CollectionAddress | None: ...

    def add(self, place: CollectionAddress, now: datetime) -> None:
        """Raises StaleVersion when the seller already has one."""

    def save(self, place: CollectionAddress, expected_version: int, now: datetime) -> None: ...


class SavedRecipients(Protocol):
    def add(self, recipient: SavedRecipient, now: datetime) -> None:
        """Raises `PhoneAlreadySavedError`."""

    def get_owned(self, scope: Scope, recipient_id: UUID) -> SavedRecipient | None:
        """Locks the row."""

    def is_owned(self, scope: Scope, recipient_id: UUID) -> bool: ...

    def save(self, recipient: SavedRecipient, now: datetime) -> None:
        """Raises `PhoneAlreadySavedError`."""


class TrackingNumbers(Protocol):
    def next(self) -> TrackingNumber: ...


@dataclass(frozen=True)
class NewPrice:
    """The quote no longer holds. The same option now costs `after`, under a new quote."""

    quote_id: str
    option_id: str
    before: Money
    after: Money


@dataclass(frozen=True)
class Goal:
    """Where the booking sends the parcel. The area is the server's, from its own record of the
    address or the location."""

    destination: Destination
    area: str


class Quotes(Protocol):
    def chosen_option(
        self,
        quote_id: str,
        option_id: str,
        *,
        seller_organisation_id: str,
        pickup_area: str,
        goal: Goal,
    ) -> ChosenOption | NewPrice | None:
        """Priced by the server. A client sends ids, never prices. None when there is no such
        quote. Raises `OtherPickupAreaError` or `OtherDestinationError`."""


class Capacity(Protocol):
    def reserve(self, parcel_id: str, location_id: str, size: ParcelSize) -> datetime | None:
        """In the caller's transaction. Returns until when the place is kept, or None when the
        location has no room. A place that is still kept stays as it is, and one that ran out is
        taken again. Raises `PlaceClosedError`."""

    def holds_place(self, parcel_id: str) -> bool: ...

    def release(self, parcel_id: str) -> None:
        """Harmless when repeated, or when nothing is held."""


@dataclass(frozen=True)
class OpeningHours:
    """In the location's own time. `weekday` is 0 for Monday."""

    weekday: int
    opens: str
    closes: str


@dataclass(frozen=True)
class LocationCard:
    id: str
    kind: Literal["POINT", "LOCKER", "DESK", "HUB"]
    name: str
    area: str
    status: str
    accepts_parcels: bool
    host_organisation_id: str
    opening_hours: tuple[OpeningHours, ...] = ()

    @property
    def serves_as(self) -> DestinationKind | None:
        """A staffed desk hands parcels over as a point does. Nobody collects from a hub."""
        kinds: dict[str, DestinationKind] = {"POINT": "POINT", "DESK": "POINT", "LOCKER": "LOCKER"}
        return kinds.get(self.kind)


class Locations(Protocol):
    def cards(self, location_ids: Collection[str]) -> Mapping[str, LocationCard]:
        """Unknown ids are left out. The number of queries does not grow with the ids."""


class Sellers(Protocol):
    def status(self, organisation_id: UUID) -> str | None:
        """`active` when the seller may do business. None when there is no such organisation."""

    def is_seller(self, organisation_id: UUID) -> bool: ...

    def in_good_standing_since(self, organisation_id: UUID) -> datetime | None:
        """When it was approved, or last reinstated. None unless it is active."""

    def terms_standing(
        self, organisation_id: UUID, now: datetime
    ) -> Literal["agreed", "not_agreed", "missing"]:
        """Whether it agreed to the terms in force now."""


@dataclass(frozen=True)
class SellerRules:
    bookings_per_person_per_minute: int
    bookings_per_seller_per_minute: int
    prepay_refusals_per_day: int
    parcels_per_day: int
    max_declared_value: Decimal
    staffed_first_parcels: int


class RulesOfSellers(Protocol):
    def of(self, seller_id: UUID | None) -> SellerRules: ...

    def limits_version(self, seller_id: UUID) -> int:
        """0 while the seller has the limits everyone starts with."""


@dataclass(frozen=True)
class NewLimits:
    parcels_per_day: int
    max_declared_value: Decimal


class LimitChanges(Protocol):
    def change(self, seller_id: UUID, version: int, limits: NewLimits, reason: str) -> int:
        """Returns the new version. Raises StaleVersion."""


class SellerRecords(Protocol):
    def of(self, seller_id: UUID) -> SellerRecord | None:
        """None when there is no such seller."""


@dataclass(frozen=True)
class PlaceLost:
    """For the seller: no place is kept for this parcel any more, and it is still booked or on its
    way there."""

    seller_id: UUID
    parcel_id: UUID
    tracking_number: str


class SellerNotices(Protocol):
    def place_lost(self, notice: PlaceLost, *, message_id: UUID, timeout: timedelta) -> None: ...


KENYA = timezone(timedelta(hours=3))


@dataclass(frozen=True)
class PlaceNews:
    """For the recipient of a parcel that waits at a place. collect_by is None while nobody can
    rely on the place."""

    parcel_id: UUID
    tracking_number: str
    phone: Secret = field(repr=False)
    place: str
    collect_by: datetime | None

    @property
    def text(self) -> str:
        if self.collect_by is None:
            return (
                f"{self.place} may not be able to give you parcel {self.tracking_number} at the"
                " moment. Ask there before you go. Your time to collect it stands still until we"
                " write again."
            )
        until = self.collect_by.astimezone(KENYA)
        return (
            f"You can collect parcel {self.tracking_number} from {self.place} again, until"
            f" {until:%d %b %H:%M}."
        )


@dataclass(frozen=True)
class RefusedParcel:
    """For the seller and for the recipient. Both hear it, because one person wrote it down."""

    parcel_id: UUID
    seller_id: UUID
    tracking_number: str
    recipient_phone: Secret = field(repr=False)
    reason: RefusalReason

    @property
    def for_seller(self) -> str:
        said = {
            "NOT_ORDERED": "it is not what they ordered",
            "DAMAGED": "it is damaged",
            "CHANGED_MIND": "they do not want it any more",
        }[self.reason]
        return (
            f"The buyer did not take parcel {self.tracking_number}: {said}. It comes back to you."
        )

    @property
    def for_recipient(self) -> str:
        return (
            f"Parcel {self.tracking_number} was written down as refused by you, and goes back to"
            " its seller. If you did not refuse it, collect it with your code now or call us."
        )


@dataclass(frozen=True)
class SealedParcel:
    parcel_id: UUID
    tracking_number: str
    phone: Secret = field(repr=False)
    goods: SealedGoods

    @property
    def text(self) -> str:
        return (
            f"Parcel {self.tracking_number} is booked for you as {NAMES[self.goods]}, which stay"
            " sealed until you have paid. You can refuse it unopened. If that is not what you"
            " ordered, tell the seller before it is sent."
        )


@dataclass(frozen=True)
class PutBackParcel:
    """Whoever delivered it says that the recipient gave it back. Only the recipient knows."""

    parcel_id: UUID
    tracking_number: str
    phone: Secret = field(repr=False)

    @property
    def text(self) -> str:
        return (
            f"Whoever delivered parcel {self.tracking_number} says that you gave it back. We are"
            " looking into it. If you still have it, or never gave it back, call us now."
        )


class RecipientNotices(Protocol):
    def put_back(self, notice: PutBackParcel, *, message_id: UUID, timeout: timedelta) -> None: ...

    def refused(self, notice: RefusedParcel, *, message_id: UUID, timeout: timedelta) -> None:
        """To both of them."""

    def sealed(self, notice: SealedParcel, *, message_id: UUID, timeout: timedelta) -> None: ...

    def place_news(self, news: PlaceNews, *, message_id: UUID, timeout: timedelta) -> None: ...


class ParcelNotices(SellerNotices, RecipientNotices, Protocol):
    """What one provider has to be able to send."""


@dataclass(frozen=True)
class PlaceOutage:
    since: datetime
    until: datetime
    people_were_told: bool


class Outages(Protocol):
    def is_owed(self, location_id: UUID) -> bool:
        """An outage goes on there, or is over and nobody was given the time back yet."""

    def take(self, outage_id: UUID) -> PlaceOutage | None:
        """Holds it. None when it goes on, or when the time was given back."""

    def settle(self, outage_id: UUID, now: datetime) -> None: ...


class PayOnDelivery(Protocol):
    """In the booking's own transaction."""

    def has_payee(self, seller_id: UUID) -> bool:
        """Whether it is on file where the seller's recipients pay. It is never taken away."""

    def expect(self, record: ParcelRecord) -> None:
        """Writes down what is owed for a parcel that was just stored, and to whom."""


class PaymentStandings(Protocol):
    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, PayOnDeliveryStatus]:
        """Parcels without a payment on delivery are left out."""

    def is_available(self, seller_id: UUID) -> bool:
        """Whether a payee is on file."""

    def waits_for_answer(self, parcel_id: UUID) -> bool:
        """The recipient says they paid, and the time we give the seller to answer is not over."""

    def was_received(self, parcel_id: UUID) -> bool:
        """The seller has the recipient's money, by their own word."""


class CodeStandings(Protocol):
    def holds_time_still(self, parcel_id: UUID) -> bool:
        """The recipient has no code that works, because somebody typed too many wrong ones, and
        support has not had enough time yet to give them another."""


class RecipientStandings(Protocol):
    def must_prepay(self, phone: str) -> bool: ...


@dataclass(frozen=True)
class RiderCard:
    name: str = field(repr=False)
    organisation_id: str


class Parties(Protocol):
    def organisation_names(self, organisation_ids: Collection[str]) -> Mapping[str, str]: ...

    def riders(self, rider_ids: Collection[str]) -> Mapping[str, RiderCard]: ...


class VisitRulesInForce(Protocol):
    def visits(self) -> VisitRules: ...


class Arrivals(Protocol):
    def arrive(self, parcel_id: UUID, location_id: UUID, at: datetime) -> Arrival | None:
        """The parcel stays where it is, and waits for its recipient there from now on. None when
        there is no such location."""


class ReturnLegs(Protocol):
    def plan(self, record: ParcelRecord) -> LegPlan:
        """From where the parcel is now to its seller, priced by the server. Raises
        `ReturnNotPricedError`."""


class Riders(Protocol):
    def employers_of(self, rider_id: UUID) -> Sequence[str]:
        """The active organisations this person rides for now. Empty for anyone else."""

    def licensees(self, organisation_ids: Sequence[str]) -> Mapping[str, Licensee]:
        """Those of them whose courier licence is in force today."""

    def papers_lacking(self, rider_id: UUID) -> Sequence[str]:
        """What this person may not carry without, by name. Empty for one who may."""

    def can_fetch_codes(self, rider_id: UUID) -> bool:
        """Whether they have a work phone that is neither on hold nor blocked."""


@dataclass(frozen=True)
class PlannedReturn:
    """by is whoever planned it. asked_by is empty for one that nobody asked for, and for one from
    before this was written down."""

    leg_id: UUID
    by: UUID | None
    asked_by: Literal["SELLER", "OUR_STAFF"] | None
    staff_reason: StaffReason | None


class Objections(Protocol):
    def did_not_ask(self, parcel_id: UUID, leg_id: UUID, sent_back_by: UUID | None) -> None:
        """Gives it to somebody of support who did not send it back. Raises Conflict with
        already_said the second time."""


class ParcelPayments(Protocol):
    def facts_for(self, parcel_id: str) -> PaymentFacts:
        """Read once per event: the rule and the aggregate must see the same answer."""


class CustodyFactsSource(Protocol):
    def facts_for(
        self, parcel: Parcel, event: CustodyEvent, payments: PaymentFacts
    ) -> CustodyFacts:
        """Adds door events and approvers, and an arrival when `parcel.needs_arrival(event)`."""
