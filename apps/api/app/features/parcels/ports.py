from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from app.features.parcels.domain.address import Address
from app.features.parcels.domain.events import ParcelEvent
from app.features.parcels.domain.facts import CustodyFacts, PaymentFacts
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import ChosenOption, LegPlan
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.domain.saved_recipient import SavedRecipient
from app.features.parcels.domain.values import Destination, DestinationKind, TrackingNumber
from app.shared.scope import Scope
from easylocker_rules import CustodyEvent, ParcelSize


class TrackingNumberTakenError(Exception):
    pass


class QuoteAlreadyBookedError(Exception):
    pass


class PhoneAlreadySavedError(Exception):
    pass


class OtherDestinationError(Exception):
    """The quote is for another place than the booking names."""


class NoRouteError(Exception):
    """No hub can move the parcel between the two areas."""


class ParcelRepository(Protocol):
    """Remembers the version it loaded, and refuses to save over a newer one."""

    def get_owned(self, scope: Scope, parcel_id: UUID) -> Parcel | None:
        """Locks the row. None when the parcel is outside the scope, as if it did not exist."""

    def get_for_custody(self, parcel_id: UUID) -> Parcel | None:
        """Locks the row. For the custody applier and jobs only, which act for no organisation."""

    def is_owned(self, scope: Scope, parcel_id: UUID) -> bool:
        """Takes no lock."""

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
        goal: Goal,
    ) -> ChosenOption | NewPrice | None:
        """Priced by the server. A client sends ids, never prices. None when there is no such
        quote. Raises `OtherDestinationError`, or `NoRouteError`."""


class Capacity(Protocol):
    def reserve(self, parcel_id: str, location_id: str, size: ParcelSize) -> bool:
        """In the caller's transaction. False when the location has no room."""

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


class RecipientStandings(Protocol):
    def must_prepay(self, phone: str) -> bool: ...


@dataclass(frozen=True)
class RiderCard:
    name: str = field(repr=False)
    organisation_id: str


class Parties(Protocol):
    def organisation_names(self, organisation_ids: Collection[str]) -> Mapping[str, str]: ...

    def riders(self, rider_ids: Collection[str]) -> Mapping[str, RiderCard]: ...


class ReturnLegs(Protocol):
    def plan(self, record: ParcelRecord) -> LegPlan:
        """From where the parcel is now to its seller, priced by the server."""


class ParcelPayments(Protocol):
    def facts_for(self, parcel_id: str) -> PaymentFacts:
        """Read once per event: the rule and the aggregate must see the same answer."""


class CustodyFactsSource(Protocol):
    def facts_for(
        self, parcel: Parcel, event: CustodyEvent, payments: PaymentFacts
    ) -> CustodyFacts:
        """Adds door events and approvers, and an arrival when `parcel.needs_arrival(event)`."""
