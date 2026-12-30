from dataclasses import dataclass, field, replace
from decimal import Decimal
from uuid import UUID, uuid4

from app.features.parcels.commands import refusals
from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.commands.new_sellers import FirstParcels, NewSellerLimits
from app.features.parcels.commands.places import PlaceKeeper
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.commands.throttle import BookingThrottle
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Booking, Parcel
from app.features.parcels.domain.quote import ChosenOption
from app.features.parcels.domain.record import Acceptance, BookedVia
from app.features.parcels.domain.refused_goods import RefusedGoodsAnswer
from app.features.parcels.domain.sealed_goods import SealedGoods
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
    CollectionAddresses,
    Goal,
    Locations,
    NewPrice,
    OtherDestinationError,
    OtherPickupAreaError,
    ParcelRepository,
    PayOnDelivery,
    QuoteAlreadyBookedError,
    Quotes,
    RecipientStandings,
    RulesOfSellers,
    SellerRules,
    Sellers,
    TrackingNumbers,
    TrackingNumberTakenError,
)
from app.shared.areas import known_area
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
    refused_goods: RefusedGoodsAnswer
    drop_off_location_id: UUID | None = None
    sealed_goods: SealedGoods | None = None
    is_discreet: bool = False


@dataclass(frozen=True)
class BookingPartners:
    """What booking asks of other features."""

    quotes: Quotes
    places: PlaceKeeper
    locations: Locations
    standings: RecipientStandings
    sellers: Sellers
    rules: RulesOfSellers
    pay_on_delivery: PayOnDelivery


class BookParcelHandler:
    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        addresses: Addresses,
        collection_addresses: CollectionAddresses,
        limits: NewSellerLimits,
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
        self._collection_addresses = collection_addresses
        self._limits = limits
        self._first_parcels = FirstParcels(parcels, partners.locations)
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
        seller_id = scope.organisation_id
        self._require_active(seller_id)
        self._limits.hold(seller_id)
        rules = self._partners.rules.of(seller_id)
        with telling_the_person():
            area = self._pickup_area(scope, seller_id)
            goal = self._goal(command.destination, scope)
            option = self._priced(command, area, goal, seller_id)
            acceptance = self._acceptance(command, area, seller_id, rules)
            booking = self._booking(command, option, acceptance, seller_id)
            self._limits.require_allowed_value(
                booking.contents.declared_value, rules, option.total.currency
            )
            self._limits.require_room_today(seller_id, rules, self._context.now())
            pays_on_delivery = not booking.expected_on_delivery.is_zero
            if pays_on_delivery:
                self._require_payee(seller_id)
                self._require_good_standing(booking.recipient.phone.e164, seller_id, rules)
            parcel = self._store(booking)
        if pays_on_delivery:
            self._partners.pay_on_delivery.expect(parcel.record)
        self._partners.places.keep(parcel)
        self._journal.record("parcel.booked", parcel)
        return parcel

    def _pickup_area(self, scope: Scope, seller_id: UUID) -> str:
        place = self._collection_addresses.of(seller_id)
        address = self._addresses.get_owned(scope, UUID(place.address_id)) if place else None
        if address is None or address.area is None:
            raise refusals.collection_address_needed()
        return known_area(address.area).name

    def _acceptance(
        self, command: BookParcel, area: str, seller_id: UUID, rules: SellerRules
    ) -> Acceptance:
        drop_off = str(command.drop_off_location_id) if command.drop_off_location_id else None
        if drop_off is not None:
            self._first_parcels.require_open_point(drop_off)
        needs_check = self._first_parcels.need_contents_seen(
            seller_id, rules, command.destination, drop_off
        )
        return Acceptance(area, drop_off, needs_check)

    def _require_active(self, seller_id: UUID) -> None:
        status = self._partners.sellers.status(seller_id)
        if status != ACTIVE:
            raise refusals.seller_not_active(status)
        terms = self._partners.sellers.terms_standing(seller_id, self._context.now())
        if terms == "missing":
            raise refusals.terms_missing()
        if terms != "agreed":
            raise refusals.terms_not_agreed()

    def _priced(self, command: BookParcel, area: str, goal: Goal, seller_id: UUID) -> ChosenOption:
        try:
            found = self._partners.quotes.chosen_option(
                str(command.quote_id),
                command.option_id,
                seller_organisation_id=str(seller_id),
                pickup_area=area,
                goal=goal,
            )
        except OtherDestinationError:
            raise refusals.destination_mismatch() from None
        except OtherPickupAreaError as other:
            raise refusals.pickup_area_mismatch(other.quoted_area, area) from None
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

    def _require_payee(self, seller_id: UUID) -> None:
        if not self._partners.pay_on_delivery.has_payee(seller_id):
            raise refusals.till_needed()

    def _require_good_standing(self, phone: str, seller_id: UUID, rules: SellerRules) -> None:
        self._throttle.standing_lookup(seller_id, rules)
        if self._partners.standings.must_prepay(phone):
            self._throttle.prepay_refusal(seller_id, rules)
            raise refusals.recipient_must_prepay()

    def _booking(
        self,
        command: BookParcel,
        option: ChosenOption,
        acceptance: Acceptance,
        seller_id: UUID,
    ) -> Booking:
        currency = option.total.currency
        declared = command.declared_value
        return Booking(
            parcel_id=str(uuid4()),
            tracking_number=self._tracking_numbers.next(),
            seller_organisation_id=str(seller_id),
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
                refused_goods=command.refused_goods,
                sealed_goods=command.sealed_goods,
                is_discreet=command.is_discreet,
                now=self._context.now(),
            ),
            option=option,
            expected_on_delivery=Money(command.pay_on_delivery, currency),
            acceptance=acceptance,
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
