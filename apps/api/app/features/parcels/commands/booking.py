from dataclasses import dataclass, field, replace
from decimal import Decimal
from uuid import UUID, uuid4

from app.features.parcels.commands import refusals
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.commands.throttle import BookingThrottle
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Booking, Parcel
from app.features.parcels.domain.quote import ChosenOption
from app.features.parcels.domain.record import BookedVia
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Destination,
    RecipientSnapshot,
    parcel_size,
)
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import (
    Addresses,
    Capacity,
    Goal,
    Locations,
    NewPrice,
    NoRouteError,
    OtherDestinationError,
    ParcelRepository,
    QuoteAlreadyBookedError,
    Quotes,
    RecipientStandings,
    Sellers,
    TrackingNumbers,
    TrackingNumberTakenError,
)
from app.shared.errors import Forbidden, Unavailable
from app.shared.request_context import RequestContext
from app.shared.scope import Scope

TRACKING_NUMBER_TRIES = 5
ACTIVE = "active"


@dataclass(frozen=True)
class BookParcel:
    """Carries no price, status, holder or seller: a client cannot choose those."""

    quote_id: UUID
    option_id: str
    destination: Destination
    recipient_name: str = field(repr=False)
    phone: str = field(repr=False)
    phone_confirmation: str = field(repr=False)
    email: str | None = field(repr=False)
    length_mm: int
    width_mm: int
    height_mm: int
    weight_g: int
    contents: str = field(repr=False)
    declared_value: Decimal | None
    accepts_prohibited_items_rule: bool
    pay_on_delivery: Decimal
    booked_via: BookedVia


@dataclass(frozen=True)
class BookingPartners:
    """What booking asks of other features."""

    quotes: Quotes
    capacity: Capacity
    locations: Locations
    standings: RecipientStandings
    sellers: Sellers


class BookParcelHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        addresses: Addresses,
        tracking_numbers: TrackingNumbers,
        partners: BookingPartners,
        journal: ParcelJournal,
        throttle: BookingThrottle,
        *,
        country: str,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._addresses = addresses
        self._tracking_numbers = tracking_numbers
        self._partners = partners
        self._journal = journal
        self._throttle = throttle
        self._country = country

    def permit(self) -> None:
        self._policy.book(self._context.actor)

    def handle(self, command: BookParcel) -> Parcel:
        scope = self._policy.book(self._context.actor)
        if scope.organisation_id is None:
            raise Forbidden
        self._require_active(scope.organisation_id)
        seller_id = str(scope.organisation_id)
        with telling_the_person():
            goal = self._goal(command.destination, scope)
            option = self._priced(command, goal, seller_id)
            booking = self._booking(command, option, seller_id)
            if not booking.expected_on_delivery.is_zero:
                self._require_good_standing(booking.recipient.phone.e164, scope.organisation_id)
            parcel = self._store(booking)
        self._reserve(parcel)
        self._journal.record("parcel.booked", parcel)
        return parcel

    def _require_active(self, seller_id: UUID) -> None:
        status = self._partners.sellers.status(seller_id)
        if status != ACTIVE:
            raise refusals.seller_not_active(status)

    def _priced(self, command: BookParcel, goal: Goal, seller_id: str) -> ChosenOption:
        try:
            found = self._partners.quotes.chosen_option(
                str(command.quote_id),
                command.option_id,
                seller_organisation_id=seller_id,
                goal=goal,
            )
        except OtherDestinationError:
            raise refusals.destination_mismatch() from None
        except NoRouteError:
            raise refusals.no_route() from None
        if found is None:
            raise refusals.quote_not_found()
        if isinstance(found, NewPrice):
            raise refusals.price_changed(found)
        return found

    def _goal(self, destination: Destination, scope: Scope) -> Goal:
        if destination.address_id is not None:
            address = self._addresses.get_owned(scope, UUID(destination.address_id))
            if address is None:
                raise refusals.address_not_found()
            if address.area is None:
                raise refusals.address_without_area()
            return Goal(destination, address.area)
        location_id = destination.location_id or ""
        location = self._partners.locations.cards([location_id]).get(location_id)
        if location is None or location.serves_as != destination.kind:
            raise refusals.location_not_found()
        if not location.accepts_parcels:
            raise refusals.location_unavailable(location)
        return Goal(destination, location.area)

    def _require_good_standing(self, phone: str, seller_id: UUID) -> None:
        self._throttle.standing_lookup(seller_id)
        if self._partners.standings.must_prepay(phone):
            self._throttle.prepay_refusal(seller_id)
            raise refusals.recipient_must_prepay()

    def _booking(self, command: BookParcel, option: ChosenOption, seller_id: str) -> Booking:
        currency = option.total.currency
        declared = command.declared_value
        return Booking(
            parcel_id=str(uuid4()),
            tracking_number=self._tracking_numbers.next(),
            seller_organisation_id=seller_id,
            booked_via=command.booked_via,
            recipient=RecipientSnapshot(
                command.recipient_name,
                ConfirmedPhone.from_entries(
                    command.phone, command.phone_confirmation, self._country
                ),
                command.email,
            ),
            size=parcel_size(
                command.length_mm, command.width_mm, command.height_mm, command.weight_g
            ),
            contents=DeclaredContents.declare(
                command.contents,
                Money(declared, currency) if declared is not None else None,
                accepts_prohibited_items_rule=command.accepts_prohibited_items_rule,
                now=self._context.now(),
            ),
            option=option,
            expected_on_delivery=Money(command.pay_on_delivery, currency),
        )

    def _store(self, booking: Booking) -> Parcel:
        for _ in range(TRACKING_NUMBER_TRIES):
            parcel = Parcel.book(booking, self._context.now())
            try:
                self._parcels.add(parcel)
            except TrackingNumberTakenError:
                booking = replace(booking, tracking_number=self._tracking_numbers.next())
            except QuoteAlreadyBookedError:
                raise refusals.quote_already_booked() from None
            else:
                return parcel
        raise Unavailable

    def _reserve(self, parcel: Parcel) -> None:
        """After the parcel is stored, because the hold points at it. A refusal undoes both."""
        location_id = parcel.record.destination.location_id
        if location_id is not None and not self._partners.capacity.reserve(
            parcel.id, location_id, parcel.record.size
        ):
            raise refusals.no_capacity(location_id)
