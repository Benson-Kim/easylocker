import re
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Literal, TypeVar, cast
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    Select,
    and_,
    bindparam,
    exists,
    false,
    func,
    literal_column,
    or_,
    select,
    true,
    tuple_,
)
from sqlalchemy.orm import Session, aliased

from app.features.holds.queries import Held, HeldStanding, HoldScope, standing_of, standings_of
from app.features.parcels.domain.facts import PayOnDeliveryStatus
from app.features.parcels.domain.legs import OPEN_LEG_STATUSES
from app.features.parcels.domain.return_request import ReturnGrounds
from app.features.parcels.domain.sealed_goods import SealedGoods
from app.features.parcels.domain.transitions import ALLOWED_STATES
from app.features.parcels.domain.values import DestinationKind
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import (
    LocationCard,
    Locations,
    Objection,
    Parties,
    PaymentStandings,
    PlannedReturn,
    RefusalAnswers,
    RiderCard,
    RulesOfSellers,
    SellerRecords,
)
from app.features.parcels.tables import (
    NEEDS_ATTENTION,
    AddressRow,
    CollectionAddressRow,
    ParcelEventRow,
    ParcelLegRow,
    ParcelRow,
    SavedRecipientRow,
    as_held,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.tenancy import within
from easylocker_rules import Holder, normalise_phone, parse_tracking_number
from easylocker_rules.custody import TERMINAL_STATES, ParcelState

Entity = TypeVar("Entity", bound=tuple[Any, ...])
MAX_NAME_WORDS = 5
MAX_HANDOFFS = 100
SIMPLE: ColumnElement[Any] = literal_column("'simple'::regconfig")
_PHONE_SUFFIX = re.compile(r"[0-9]{4}")
_WORDS = re.compile(r"[^\W_]+")


@dataclass(frozen=True)
class ParcelFilter:
    search: str | None = field(default=None, repr=False)
    statuses: Collection[ParcelState] = ()
    destination_kinds: Collection[DestinationKind] = ()
    booked_from: datetime | None = None
    booked_before: datetime | None = None
    needs_attention: bool = False
    held_by_rider: UUID | None = None


@dataclass(frozen=True)
class AddressCard:
    id: UUID
    text: str = field(repr=False)
    landmark: str | None = field(repr=False)
    area: str | None = field(repr=False)
    pin_latitude: float | None = field(repr=False)
    pin_longitude: float | None = field(repr=False)


@dataclass(frozen=True)
class DestinationCard:
    """Either a location or an address. `name` is what a list shows."""

    kind: str
    name: str | None = field(repr=False)
    location: LocationCard | None = None
    address: AddressCard | None = None


@dataclass(frozen=True)
class ParcelSummary:
    id: UUID
    organisation_id: UUID
    version: int
    created_at: datetime
    tracking_number: str
    status: str
    recipient_name: str = field(repr=False)
    destination: DestinationCard
    pay_on_delivery: Decimal
    pay_on_delivery_status: PayOnDeliveryStatus | None
    currency: str


@dataclass(frozen=True)
class PartyCard:
    """Who held the parcel. `person` is set only for someone of the reader's own organisation."""

    kind: str
    organisation: str | None = None
    place: str | None = None
    person: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Handoff:
    movement: str
    from_party: PartyCard
    to_party: PartyCard
    occurred_at: datetime
    recorded_at: datetime
    unconfirmed: bool
    on_paper: bool
    correction_id: UUID | None


@dataclass(frozen=True)
class CarrierShown:
    name: str
    licence_number: str


@dataclass(frozen=True)
class ParcelDetail:
    row: ParcelRow
    pay_on_delivery_status: PayOnDeliveryStatus | None
    pay_on_delivery_available: bool
    destination: DestinationCard
    carriers: Sequence[CarrierShown]
    handoffs: Sequence[Handoff]
    has_earlier_handoffs: bool
    can_cancel: bool
    can_request_return: bool
    buyer_may_object_until: datetime | None
    contact_withheld: bool
    on_hold: bool
    planned_return: PlannedReturn | None


@dataclass(frozen=True)
class ContactCard:
    parcel_id: UUID
    organisation_id: UUID
    phone: str = field(repr=False)
    email: str | None = field(repr=False)


@dataclass(frozen=True)
class RecipientCard:
    id: UUID
    organisation_id: UUID
    version: int
    created_at: datetime
    name: str = field(repr=False)
    phone: str = field(repr=False)
    email: str | None = field(repr=False)
    address: AddressCard | None


def _name_matches(name: Any, text: str) -> ColumnElement[bool]:
    """Every word typed starts some word of the name. Only letters and digits are taken from the
    text, so nothing in it can act as a search operator."""
    words = _WORDS.findall(text)[:MAX_NAME_WORDS]
    if not words:
        return false()
    query = " & ".join(f"'{word}':*" for word in words)
    return func.to_tsvector(SIMPLE, name).op("@@", is_comparison=True)(
        func.to_tsquery(SIMPLE, query)
    )


SearchKind = Literal["tracking_number", "phone", "phone_suffix", "name"]


def _parcel_search(text: str, country: str) -> tuple[SearchKind, ColumnElement[bool]]:
    """Reads the text as the most exact thing it can be: a tracking number, a phone number, the
    last four digits of one, or words of a name. Each has an index of its own."""
    tracking_number = parse_tracking_number(text)
    if tracking_number is not None:
        return "tracking_number", ParcelRow.tracking_number == tracking_number
    phone = normalise_phone(text, country)
    if phone is not None:
        return "phone", ParcelRow.recipient_phone == phone
    if _PHONE_SUFFIX.fullmatch(text):
        suffix = func.right(ParcelRow.recipient_phone, literal_column("4"))
        return "phone_suffix", suffix == text
    return "name", _name_matches(ParcelRow.recipient_name, text)


def _recipient_search(text: str, country: str) -> tuple[SearchKind, ColumnElement[bool]]:
    phone = normalise_phone(text, country)
    if phone is not None:
        return "phone", SavedRecipientRow.phone == phone
    return "name", _name_matches(SavedRecipientRow.name, text)


def _needs_attention() -> ColumnElement[bool]:
    """Written into the statement, not sent beside it, so that the partial index can be used.
    Payments that wait for the seller have a list of their own, in pay_on_delivery."""
    return ParcelRow.status.in_(
        bindparam("needs_attention", NEEDS_ATTENTION, expanding=True, literal_execute=True)
    )


def _filtered(
    statement: Select[tuple[ParcelRow]], wanted: ParcelFilter, country: str
) -> Select[tuple[ParcelRow]]:
    if wanted.search:
        statement = statement.where(_parcel_search(wanted.search, country)[1])
    if wanted.statuses:
        statement = statement.where(ParcelRow.status.in_(list(wanted.statuses)))
    if wanted.destination_kinds:
        statement = statement.where(ParcelRow.destination_kind.in_(list(wanted.destination_kinds)))
    if wanted.booked_from:
        statement = statement.where(ParcelRow.created_at >= wanted.booked_from)
    if wanted.booked_before:
        statement = statement.where(ParcelRow.created_at < wanted.booked_before)
    if wanted.held_by_rider:
        statement = statement.where(
            ParcelRow.holder_kind == "RIDER", ParcelRow.holder_id == wanted.held_by_rider
        )
    if wanted.needs_attention:
        statement = statement.where(_needs_attention())
    return statement


def _as_stored(statement: Select[Entity]) -> Select[Entity]:
    """A command may have changed the row in this session, past what the session remembers."""
    return statement.execution_options(populate_existing=True)


class ParcelQueries:
    def __init__(
        self,
        session: Session,
        policy: ParcelPolicy,
        locations: Locations,
        parties: Parties,
        payments: PaymentStandings,
        refusals: RefusalAnswers,
        *,
        country: str,
        attempt_limit: int,
    ) -> None:
        self._session = session
        self._payments = payments
        self._refusals = refusals
        self._policy = policy
        self._locations = locations
        self._parties = parties
        self._country = country
        self._attempt_limit = attempt_limit

    def search_kind(self, wanted: ParcelFilter) -> SearchKind | None:
        return _parcel_search(wanted.search, self._country)[0] if wanted.search else None

    def page(self, actor: Actor, wanted: ParcelFilter, request: PageRequest) -> Page[ParcelSummary]:
        scope = self._policy.read_parcels(actor)
        page = fetch_page(
            self._session,
            _filtered(within(select(ParcelRow), ParcelRow, scope), wanted, self._country),
            request,
            created_at=ParcelRow.created_at,
            row_id=ParcelRow.id,
        )
        destinations = self._destinations(page.items, scope)
        payments = self._payments.of([row.id for row in page.items if row.cod_expected])
        summaries = [
            ParcelSummary(
                id=row.id,
                organisation_id=row.organisation_id,
                version=row.version,
                created_at=row.created_at,
                tracking_number=row.tracking_number,
                status=row.status,
                recipient_name=row.recipient_name,
                destination=destinations[row.id],
                pay_on_delivery=row.cod_expected,
                pay_on_delivery_status=payments.get(row.id),
                currency=row.currency,
            )
            for row in page.items
        ]
        return Page(summaries, page.next_cursor)

    def one(self, actor: Actor, parcel_id: UUID) -> ParcelDetail:
        scope = self._policy.read_parcels(actor)
        found = within(select(ParcelRow).where(ParcelRow.id == parcel_id), ParcelRow, scope)
        row = self._session.scalars(_as_stored(found)).one_or_none()
        if row is None:
            raise NotFound("Parcel not found.")
        destination = self._destinations([row], scope)[row.id]
        legs = self._session.scalars(
            _as_stored(within(select(ParcelLegRow), ParcelLegRow, ParcelLegRow.parcel_id == row.id))
        ).all()
        handoffs, has_earlier = self._handoffs(row, legs, actor.organisation_id)
        on_hold = standing_of(self._session, as_held(row)).since is not None
        objection = self._objection(row)
        return ParcelDetail(
            row=row,
            pay_on_delivery_status=self._payments.of([row.id]).get(row.id)
            if row.cod_expected
            else None,
            pay_on_delivery_available=self.takes_pay_on_delivery(actor),
            destination=destination,
            carriers=carriers_of(legs),
            handoffs=handoffs,
            has_earlier_handoffs=has_earlier,
            can_cancel=self._policy.may_cancel(actor)
            and not on_hold
            and row.status in ALLOWED_STATES["cancel"],
            can_request_return=self._policy.may_request_return(actor)
            and not on_hold
            and self._grounds(actor, row, legs, destination).reason() is not None
            and objection.answer == "AGREED",
            buyer_may_object_until=objection.until if objection.answer == "NOT_YET" else None,
            contact_withheld=scope.everything,
            on_hold=on_hold,
            planned_return=planned_return(self._session, row.id)
            if any(leg.kind == "RETURN" for leg in legs)
            else None,
        )

    def contact(self, actor: Actor, parcel_id: UUID) -> ContactCard:
        """How to reach the recipient, as the seller typed it at booking."""
        row, scope = ParcelRow, self._policy.read_parcels(actor)
        wanted = select(row.id, row.organisation_id, row.recipient_phone, row.recipient_email)
        found = self._session.execute(within(wanted.where(row.id == parcel_id), row, scope)).first()
        if found is None:
            raise NotFound("Parcel not found.")
        return ContactCard(*found)

    def takes_pay_on_delivery(self, actor: Actor) -> bool:
        """Whether the organisation this person acts for can book with pay on delivery."""
        seller_id = actor.organisation_id
        return seller_id is not None and self._payments.is_available(seller_id)

    def _objection(self, row: ParcelRow) -> Objection:
        """Nothing stands in the way of a parcel that nobody else says was refused."""
        is_told_by_others = row.door_refused_at is not None and not row.refused_by_recipient
        waits = row.status in ("IN_TRANSIT", "AT_HUB", "EXPIRED") and not row.refusal_in_doubt
        if row.door_refused_at is None or not (is_told_by_others and waits and row.refusal_reason):
            return Objection("AGREED")
        return self._refusals.of(row.id, row.door_refused_at)

    def _grounds(
        self,
        actor: Actor,
        row: ParcelRow,
        legs: Sequence[ParcelLegRow],
        destination: DestinationCard,
    ) -> ReturnGrounds:
        location = destination.location
        return ReturnGrounds(
            status=cast(ParcelState, row.status),
            already_planned=any(
                leg.kind == "RETURN" and leg.status in OPEN_LEG_STATUSES for leg in legs
            ),
            refused_at_door=row.door_refused_at is not None,
            refusal_in_doubt=row.door_refused_at is not None and row.refusal_in_doubt,
            failed_attempts=row.failed_attempts,
            attempt_limit=self._attempt_limit,
            destination_unavailable=location is not None and not location.accepts_parcels,
            uncounted_visits=row.uncounted_visits,
            by_our_staff=self._policy.request_return(actor).everything,
        )

    def _destinations(
        self, rows: Sequence[ParcelRow], scope: Scope
    ) -> Mapping[UUID, DestinationCard]:
        """One lookup for all the locations and one for all the addresses, whatever the page."""
        location_ids = {str(r.destination_location_id) for r in rows if r.destination_location_id}
        locations = self._locations.cards(location_ids) if location_ids else {}
        addresses = _address_cards(self._session, scope, [r.destination_address_id for r in rows])
        cards = {}
        for row in rows:
            location = locations.get(str(row.destination_location_id))
            address = addresses.get(row.destination_address_id)
            name = location.name if location else None
            if address:
                name = address.landmark or address.text
            cards[row.id] = DestinationCard(row.destination_kind, name, location, address)
        return cards

    def _handoffs(
        self, row: ParcelRow, legs: Sequence[ParcelLegRow], reader: UUID | None
    ) -> tuple[Sequence[Handoff], bool]:
        """Oldest first, and only the newest ones when there are too many. Nothing later than the
        version of the row that was read, so that the two agree."""
        newest = self._session.scalars(
            within(select(ParcelEventRow), ParcelEventRow, ParcelEventRow.parcel_id == row.id)
            .where(
                ParcelEventRow.type == "CustodyChanged",
                ParcelEventRow.parcel_version <= row.version,
            )
            .order_by(ParcelEventRow.parcel_version.desc(), ParcelEventRow.ordinal.desc())
            .limit(MAX_HANDOFFS + 1)
        ).all()
        events = newest[:MAX_HANDOFFS][::-1]
        holders = [event.data[side] for event in events for side in ("from_holder", "to_holder")]
        people = _HolderCards.load(holders, row, legs, self._locations, self._parties, reader)
        waiting = [_ends(handoff) for handoff in row.unconfirmed_handoffs]
        handoffs = [
            Handoff(
                movement=event.data["movement"],
                from_party=people.card(event.data["from_holder"]),
                to_party=people.card(event.data["to_holder"]),
                occurred_at=event.occurred_at,
                recorded_at=event.created_at,
                unconfirmed=_ends(event.data) in waiting,
                on_paper=event.data["manual"],
                correction_id=_correction_behind(event),
            )
            for event in events
        ]
        return handoffs, len(newest) > MAX_HANDOFFS


def carriers_of(legs: Sequence[ParcelLegRow]) -> list[CarrierShown]:
    """Who carries it or carried it, in the order of its way. A leg that was given to somebody
    else before it began had no part in it."""
    named = [
        CarrierShown(leg.carrier_name, leg.carrier_licence)
        for leg in sorted(legs, key=lambda leg: (leg.stage, leg.seq))
        if leg.carrier_name and leg.carrier_licence and leg.status != "SUPERSEDED"
    ]
    return list(dict.fromkeys(named))


def _correction_behind(event: ParcelEventRow) -> UUID | None:
    """No device reported a correction, so the correction is both its cause and its hand-over.
    What a device reports has two ids for these."""
    cause = event.cause_id
    return cause if cause is not None and event.data["handover_id"] == str(cause) else None


def _ends(handoff: Mapping[str, Any]) -> tuple[Any, ...]:
    return handoff["handover_id"], handoff["from_holder"], handoff["to_holder"]


@dataclass(frozen=True)
class _HolderCards:
    """Turns holders into what this reader may know: the organisation and role of others, and the
    name of a colleague."""

    places: Mapping[str, LocationCard]
    riders: Mapping[str, RiderCard]
    carriers: Mapping[str, str]
    organisations: Mapping[str, str]
    seller_id: str
    destination_id: str
    reader: str

    @classmethod
    def load(
        cls,
        holders: Sequence[Mapping[str, str]],
        row: ParcelRow,
        legs: Sequence[ParcelLegRow],
        locations: Locations,
        parties: Parties,
        reader: UUID | None,
    ) -> "_HolderCards":
        seller_id, destination_id = str(row.organisation_id), str(row.destination_location_id)
        location_ids = {
            holder["id"] if holder["kind"] == "LOCATION" else destination_id
            for holder in holders
            if holder["kind"] in ("LOCATION", "COMPARTMENT")
        }
        rider_ids = {holder["id"] for holder in holders if holder["kind"] == "RIDER"}
        places = locations.cards(location_ids) if location_ids else {}
        riders = parties.riders(rider_ids) if rider_ids else {}
        carriers = {
            str(leg.rider_id): str(leg.carrier_organisation_id)
            for leg in legs
            if leg.rider_id and leg.carrier_organisation_id
        }
        wanted = {seller_id, *carriers.values()}
        wanted |= {place.host_organisation_id for place in places.values()}
        wanted |= {rider.organisation_id for rider in riders.values()}
        names = parties.organisation_names(wanted) if holders else {}
        return cls(places, riders, carriers, names, seller_id, destination_id, str(reader))

    def card(self, holder: Mapping[str, str]) -> PartyCard:
        kind, holder_id = holder["kind"], holder["id"]
        if kind == "RIDER":
            return self._rider(holder_id)
        if kind == "SELLER":
            return PartyCard(kind, self.organisations.get(self.seller_id))
        place = self.places.get(self.destination_id if kind == "COMPARTMENT" else holder_id)
        if kind in ("LOCATION", "COMPARTMENT") and place is not None:
            return PartyCard(kind, self.organisations.get(place.host_organisation_id), place.name)
        return PartyCard(kind)

    def _rider(self, rider_id: str) -> PartyCard:
        rider = self.riders.get(rider_id)
        if rider is None:
            return PartyCard("RIDER", self.organisations.get(self.carriers.get(rider_id, "")))
        name = rider.name if rider.organisation_id == self.reader else None
        return PartyCard("RIDER", self.organisations.get(rider.organisation_id), person=name)


def _address_cards(
    session: Session, scope: Scope, address_ids: Collection[UUID | None]
) -> Mapping[UUID | None, AddressCard]:
    wanted = {address_id for address_id in address_ids if address_id is not None}
    if not wanted:
        return {}
    rows = session.scalars(
        within(select(AddressRow).where(AddressRow.id.in_(wanted)), AddressRow, scope)
    )
    return {
        row.id: AddressCard(
            row.id,
            row.free_text,
            row.landmark,
            row.area,
            row.pin_latitude,
            row.pin_longitude,
        )
        for row in rows
    }


def pin_of(session: Session, address_id: UUID) -> tuple[float, float] | None:
    """Latitude and longitude, when the seller put the address on the map."""
    row = AddressRow
    statement = select(row.pin_latitude, row.pin_longitude).where(row.id == address_id)
    found = session.execute(within(statement, row, Scope.all_organisations())).first()
    if found is None or found.pin_latitude is None or found.pin_longitude is None:
        return None
    return found.pin_latitude, found.pin_longitude


EVERY_PARCEL = Scope.all_organisations()
MOVING = ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "RETURNING")


def where_it_goes(session: Session, parcels: Collection[UUID]) -> dict[UUID, tuple[bool, UUID]]:
    """Whether the end is an address, and the id of that address or location."""
    row = ParcelRow
    statement = select(row.id, row.destination_address_id, row.destination_location_id)
    statement = within(statement.where(row.id.in_(parcels)), row, EVERY_PARCEL)
    return {
        found.id: (found.destination_address_id is not None, place)
        for found in session.execute(statement)
        if (place := found.destination_address_id or found.destination_location_id) is not None
    }


def parcels_going_on() -> Select[tuple[UUID]]:
    """The parcels that have not ended, to use inside another query, which says whose it reads."""
    running = ParcelRow.status.not_in(sorted(TERMINAL_STATES))
    return within(select(ParcelRow.id).where(running), ParcelRow, EVERY_PARCEL)


def parcels_ended_without_delivery() -> Select[tuple[UUID]]:
    """As parcels_going_on, for those that ended and never reached their recipient."""
    ended = ParcelRow.status.in_(sorted(TERMINAL_STATES - {"DELIVERED"}))
    return within(select(ParcelRow.id).where(ended), ParcelRow, EVERY_PARCEL)


DUE_AT_ONCE = 200


def _with_riders() -> ColumnElement[bool]:
    return and_(ParcelRow.holder_kind == "RIDER", ParcelRow.status.not_in(sorted(TERMINAL_STATES)))


def riders_overdue(session: Session, moment: datetime) -> Mapping[UUID, datetime]:
    """Riders who have parcels and took or handed on the last of them before this moment, with
    when that was."""
    row, last = ParcelRow, func.max(ParcelRow.updated_at)
    statement = select(row.holder_id, last).where(_with_riders()).group_by(row.holder_id)
    found = session.execute(within(statement.having(last <= moment), row, EVERY_PARCEL))
    return {rider_id: moved_at for rider_id, moved_at in found}


def last_move_of(session: Session, rider_id: UUID) -> datetime | None:
    """None when they have nothing."""
    statement = select(func.max(ParcelRow.updated_at)).where(
        _with_riders(), ParcelRow.holder_id == rider_id
    )
    found: datetime | None = session.scalar(within(statement, ParcelRow, EVERY_PARCEL))
    return found


def carries_for(session: Session, rider_id: UUID, organisation_id: UUID) -> bool:
    """A parcel counts for this carrier unless the rider's open leg names another one."""
    leg = ParcelLegRow
    for_another = and_(
        leg.parcel_id == ParcelRow.id,
        leg.rider_id == rider_id,
        leg.status.in_(OPEN_LEG_STATUSES),
        leg.carrier_organisation_id != organisation_id,
    )
    statement = select(ParcelRow.id).where(
        _with_riders(),
        ParcelRow.holder_id == rider_id,
        ~within(select(leg.id), leg, for_another).exists(),
    )
    return session.scalar(within(statement.limit(1), ParcelRow, EVERY_PARCEL)) is not None


def standing_still(
    session: Session, limits: Mapping[str, timedelta], now: datetime
) -> Iterator[tuple[UUID, str]]:
    """Parcels to which nothing has happened for longer than their state allows, with that state,
    in the order they were booked."""
    row = ParcelRow
    for status, limit in limits.items():
        after = None
        while True:
            statement = select(row.created_at, row.id).where(
                row.status == status, row.updated_at <= now - limit
            )
            if after is not None:
                statement = statement.where(tuple_(row.created_at, row.id) > tuple_(*after))
            statement = statement.order_by(row.created_at, row.id).limit(DUE_AT_ONCE)
            found = session.execute(within(statement, row, EVERY_PARCEL)).all()
            yield from ((parcel_id, status) for _, parcel_id in found)
            if len(found) < DUE_AT_ONCE:
                break
            after = found[-1]


def without_hand_off_since(
    session: Session, moment: datetime, after: UUID | None, limit: int
) -> Sequence[UUID]:
    """On their way with us, and nobody recorded a hand-off since. In the order of their ids."""
    row, event = ParcelRow, ParcelEventRow
    moved = (
        within(select(event.id), event, event.parcel_id == row.id)
        .where(event.type == "CustodyChanged", event.created_at > moment)
        .exists()
    )
    statement = select(row.id).where(row.status.in_(MOVING), row.created_at <= moment, ~moved)
    if after is not None:
        statement = statement.where(row.id > after)
    return session.scalars(within(statement.order_by(row.id).limit(limit), row, EVERY_PARCEL)).all()


@dataclass(frozen=True)
class ParcelInClaim:
    """answers: who had it when it went wrong. For a delivered one that is who gave it out, and
    while a hand-off is not confirmed, who says that they gave it on."""

    status: str
    changed_at: datetime
    answers: Holder


def parcel_shown(session: Session, parcel_id: UUID) -> ParcelInClaim:
    row = session.scalars(
        within(select(ParcelRow), ParcelRow, EVERY_PARCEL).where(ParcelRow.id == parcel_id)
    ).one()
    waiting = row.unconfirmed_handoffs
    answers = Holder(row.holder_kind, str(row.holder_id))
    if row.delivered_from_kind and row.delivered_from_id and row.status == "DELIVERED":
        answers = Holder(row.delivered_from_kind, str(row.delivered_from_id))
    if waiting:
        answers = Holder(**waiting[0]["from_holder"])
    return ParcelInClaim(row.status, row.updated_at, answers)


def last_hand_off_at(session: Session, parcel_id: UUID) -> datetime | None:
    """When the newest one was recorded here."""
    event = ParcelEventRow
    its = and_(event.parcel_id == parcel_id, event.type == "CustodyChanged")
    found: datetime | None = session.scalar(within(select(func.max(event.created_at)), event, its))
    return found


def sent_to_same_number(session: Session, parcel_id: UUID, since: datetime) -> Sequence[UUID]:
    """The newest other parcels to the recipient of this one."""
    row, other = ParcelRow, aliased(ParcelRow)
    phone = select(row.recipient_phone).where(row.id == parcel_id)
    number = session.scalar(within(phone, row, EVERY_PARCEL))
    theirs = select(other.id).where(
        other.recipient_phone == number, other.id != parcel_id, other.created_at >= since
    )
    newest = theirs.order_by(other.created_at.desc(), other.id).limit(MAX_HANDOFFS)
    return session.scalars(within(newest, other, EVERY_PARCEL)).all()


def changed_at(session: Session, parcel_id: UUID) -> datetime | None:
    statement = select(ParcelRow.updated_at).where(ParcelRow.id == parcel_id)
    found: datetime | None = session.scalar(within(statement, ParcelRow, EVERY_PARCEL))
    return found


def is_for_its_recipient(session: Session, parcel_id: UUID) -> bool:
    """It has not ended, is not in dispute, and does not go back."""
    states = sorted(ALLOWED_STATES["HANDOVER"])
    statement = select(ParcelRow.id).where(ParcelRow.id == parcel_id, ParcelRow.status.in_(states))
    return session.scalar(within(statement, ParcelRow, EVERY_PARCEL)) is not None


def is_going_on(session: Session, parcel_id: UUID) -> bool:
    return session.scalar(parcels_going_on().where(ParcelRow.id == parcel_id)) is not None


def overdue_for_collection(session: Session, now: datetime) -> Iterator[UUID]:
    """Parcels whose last day to collect is over and does not stand still, longest over first."""
    row, after = ParcelRow, None
    while True:
        statement = select(row.pickup_deadline, row.id).where(
            row.status.in_(("AT_POINT", "IN_LOCKER")),
            row.pickup_deadline <= now,
            row.deadline_paused_since.is_(None),
        )
        if after is not None:
            statement = statement.where(tuple_(row.pickup_deadline, row.id) > tuple_(*after))
        statement = statement.order_by(row.pickup_deadline, row.id).limit(DUE_AT_ONCE)
        found = session.execute(within(statement, row, EVERY_PARCEL)).all()
        yield from (parcel_id for _, parcel_id in found)
        if len(found) < DUE_AT_ONCE:
            return
        after = found[-1]


def select_paid_on_delivery(
    booked_since: datetime, *, unless: Callable[[ColumnElement[UUID]], ColumnElement[bool]]
) -> Select[tuple[UUID, UUID, Decimal, str]]:
    """Id, seller, amount and currency of parcels that expect a payment. `unless` leaves some out
    by their id."""
    statement = select(
        ParcelRow.id, ParcelRow.organisation_id, ParcelRow.cod_expected, ParcelRow.currency
    ).where(
        ParcelRow.created_at >= booked_since,
        ParcelRow.cod_expected > 0,
        ~unless(ParcelRow.id.expression),
    )
    return within(statement, ParcelRow, EVERY_PARCEL)


@dataclass(frozen=True)
class ParcelContact:
    """Whom a parcel goes to, for the way in of people without an account."""

    id: UUID
    tracking_number: str = field(repr=False)
    recipient_phone: str = field(repr=False)
    status: str
    changed_at: datetime


def _contact(
    session: Session, condition: ColumnElement[bool], scope: Scope
) -> ParcelContact | None:
    row = ParcelRow
    statement = select(
        row.id, row.tracking_number, row.recipient_phone, row.status, row.updated_at
    ).where(condition)
    found = session.execute(within(statement, row, scope)).one_or_none()
    return ParcelContact(*found) if found else None


def contact_with_number(session: Session, tracking_number: str) -> ParcelContact | None:
    return _contact(session, ParcelRow.tracking_number == tracking_number, EVERY_PARCEL)


def contact_of(
    session: Session, parcel_id: UUID, scope: Scope | None = None
) -> ParcelContact | None:
    return _contact(session, ParcelRow.id == parcel_id, scope or EVERY_PARCEL)


@dataclass(frozen=True)
class ParcelLabel:
    """What a list of another feature shows of a parcel."""

    tracking_number: str
    status: str
    recipient_name: str = field(repr=False)
    pickup_deadline: datetime | None


def parcel_labels(
    session: Session, scope: Scope, parcel_ids: Collection[UUID]
) -> Mapping[UUID, ParcelLabel]:
    row = ParcelRow
    statement = select(
        row.id, row.tracking_number, row.status, row.recipient_name, row.pickup_deadline
    ).where(row.id.in_(parcel_ids))
    found = session.execute(within(statement, row, scope))
    return {parcel_id: ParcelLabel(*label) for parcel_id, *label in found}


def covered_by(
    session: Session, scope: HoldScope, subject_id: UUID | None, after: UUID | None, limit: int
) -> Sequence[UUID]:
    """The parcels a hold covers that have not ended, in the order in which to lock them."""
    row = ParcelRow
    at_place = or_(
        and_(row.holder_kind == "LOCATION", row.holder_id == subject_id),
        and_(row.holder_kind == "COMPARTMENT", row.destination_location_id == subject_id),
    )
    covered = {
        HoldScope.PARCEL: row.id == subject_id,
        HoldScope.SELLER: row.organisation_id == subject_id,
        HoldScope.PLACE: at_place,
        HoldScope.EVERYTHING: true(),
    }[scope]
    statement = select(row.id).where(covered, row.status.not_in(TERMINAL_STATES))
    if after is not None:
        statement = statement.where(row.id > after)
    statement = statement.order_by(row.id).limit(limit)
    return session.scalars(within(statement, row, EVERY_PARCEL)).all()


def hold_on(session: Session, parcel_id: UUID) -> HeldStanding | None:
    """The one question about a hold, for whoever is about to move a parcel, to give out its code
    or to tell somebody to come for it. None when it may go on. A `Parcel` loaded from
    `ParcelRepository` was asked already and refuses by itself."""
    found = parcel_as_held(session, parcel_id)
    standing = standing_of(session, found) if found else None
    return standing if standing and standing.since else None


def on_hold_among(session: Session, parcel_ids: Collection[UUID]) -> frozenset[UUID]:
    """Those that do not move because people stopped them."""
    rows = session.scalars(
        within(select(ParcelRow), ParcelRow, EVERY_PARCEL).where(ParcelRow.id.in_(parcel_ids))
    ).all()
    found = standings_of(session, [as_held(row) for row in rows])
    return frozenset(parcel_id for parcel_id, one in found.items() if one.since is not None)


def held_since(session: Session, parcel_id: UUID, giver: Holder) -> datetime | None:
    """Since when this parcel should not leave whoever gives it out. Asked before it moves, and
    with who gave it, because a hold can be on the place."""
    found = parcel_as_held(session, parcel_id)
    if found is None:
        return None
    place = UUID(giver.id) if giver.kind == "LOCATION" else None
    return standing_of(session, replace(found, place_id=place)).since


def parcel_as_held(session: Session, parcel_id: UUID) -> Held | None:
    row = session.scalars(
        within(select(ParcelRow), ParcelRow, EVERY_PARCEL).where(ParcelRow.id == parcel_id)
    ).one_or_none()
    return as_held(row) if row else None


@dataclass(frozen=True)
class ShopParcel:
    """A parcel at a place or on its way there, for whoever runs the place. next_leg has the
    rider and the carrier who are to fetch it, when somebody planned that."""

    id: UUID
    created_at: datetime
    tracking_number: str
    recipient_name: str = field(repr=False)
    buyer_key: UUID
    seller_id: UUID
    status: str
    contents: str = field(repr=False)
    contents_check_required: bool
    is_sealed: bool
    last_day: datetime | None
    cod_expected: Decimal
    currency: str
    destination_kind: str
    destination_location_id: UUID | None
    destination_area: str | None
    is_going_back: bool
    next_leg: tuple[UUID | None, UUID | None] | None


def shop_parcels(
    session: Session, location_id: UUID, request: PageRequest, *, expected: bool
) -> Page[ShopParcel]:
    """expected are those on their way to be collected here, and those that their seller drops off
    here. The others are here by the record, whatever they are here for."""
    row = ParcelRow
    wanted = _on_the_way_to(location_id) if expected else _held_at(location_id)
    statement = within(select(row).where(wanted), row, EVERY_PARCEL)
    page = fetch_page(session, statement, request, created_at=row.created_at, row_id=row.id)
    rows = page.items
    legs = _open_legs(session, [item.id for item in rows])
    keys = _buyer_keys(session, wanted, {item.recipient_phone for item in rows})
    areas = _areas(session, [item.destination_address_id for item in rows])
    return Page([_shop_parcel(item, legs, keys, areas) for item in rows], page.next_cursor)


def _held_at(location_id: UUID) -> ColumnElement[bool]:
    row = ParcelRow
    return and_(
        row.holder_kind == "LOCATION",
        row.holder_id == location_id,
        row.status.not_in(sorted(TERMINAL_STATES)),
    )


def _on_the_way_to(location_id: UUID) -> ColumnElement[bool]:
    row, leg = ParcelRow, ParcelLegRow
    back = and_(leg.parcel_id == row.id, leg.kind == "RETURN", leg.status.in_(OPEN_LEG_STATUSES))
    coming = and_(
        row.destination_location_id == location_id,
        row.status.in_(["IN_TRANSIT", "AT_HUB"]),
        row.holder_id != location_id,
        ~within(select(leg.id), leg, back).exists(),
    )
    dropped_off = and_(row.drop_off_location_id == location_id, row.status.in_(["BOOKED", "READY"]))
    return or_(coming, dropped_off)


def _open_legs(
    session: Session, parcel_ids: Collection[UUID]
) -> Mapping[UUID, Sequence[ParcelLegRow]]:
    """In the order in which they are travelled."""
    row = ParcelLegRow
    mine = and_(row.parcel_id.in_(parcel_ids), row.status.in_(OPEN_LEG_STATUSES))
    found: dict[UUID, list[ParcelLegRow]] = {parcel_id: [] for parcel_id in parcel_ids}
    for leg in session.scalars(within(select(row), row, mine).order_by(row.stage, row.seq)):
        found[leg.parcel_id].append(leg)
    return found


def _buyer_keys(
    session: Session, wanted: ColumnElement[bool], phones: Collection[str]
) -> Mapping[str, UUID]:
    """The first parcel of each buyer stands for them, so that no form of the number leaves."""
    row = ParcelRow
    statement = (
        select(row.recipient_phone, row.id)
        .where(wanted, row.recipient_phone.in_(phones))
        .distinct(row.recipient_phone)
        .order_by(row.recipient_phone, row.created_at, row.id)
    )
    return {phone: key for phone, key in session.execute(within(statement, row, EVERY_PARCEL))}


def _areas(session: Session, address_ids: Collection[UUID | None]) -> Mapping[UUID, str | None]:
    row = AddressRow
    wanted = {address_id for address_id in address_ids if address_id is not None}
    statement = select(row.id, row.area).where(row.id.in_(wanted))
    found = session.execute(within(statement, row, EVERY_PARCEL))
    return {address_id: area for address_id, area in found}


def _shop_parcel(
    row: ParcelRow,
    legs: Mapping[UUID, Sequence[ParcelLegRow]],
    keys: Mapping[str, UUID],
    areas: Mapping[UUID, str | None],
) -> ShopParcel:
    open_legs, last_day = legs[row.id], row.pickup_deadline
    if last_day is not None:
        last_day = None if row.deadline_paused_since else last_day + row.deadline_paused
    address_id = row.destination_address_id
    following = next((leg for leg in open_legs if leg.status != "IN_PROGRESS"), None)
    return ShopParcel(
        id=row.id,
        created_at=row.created_at,
        tracking_number=row.tracking_number,
        recipient_name=row.recipient_name,
        buyer_key=keys[row.recipient_phone],
        seller_id=row.organisation_id,
        status=row.status,
        contents=row.contents,
        contents_check_required=row.contents_check_required,
        is_sealed=row.sealed_goods is not None,
        last_day=last_day,
        cod_expected=row.cod_expected,
        currency=row.currency,
        destination_kind=row.destination_kind,
        destination_location_id=row.destination_location_id,
        destination_area=areas.get(address_id) if address_id else None,
        is_going_back=any(leg.kind == "RETURN" for leg in open_legs),
        next_leg=(following.rider_id, following.carrier_organisation_id) if following else None,
    )


def is_held_at(session: Session, parcel_id: UUID, location_id: UUID) -> bool:
    row = ParcelRow
    statement = select(row.id).where(row.id == parcel_id, _held_at(location_id))
    return session.scalars(within(statement, row, EVERY_PARCEL)).one_or_none() is not None


def refusal_in_doubt(session: Session, parcel_id: UUID) -> bool:
    row = ParcelRow
    statement = select(row.id).where(
        row.id == parcel_id,
        row.door_refused_at.is_not(None),
        row.refusal_in_doubt,
        row.status.in_(["IN_TRANSIT", "AT_HUB", "EXPIRED"]),
    )
    return session.scalars(within(statement, row, EVERY_PARCEL)).one_or_none() is not None


@dataclass(frozen=True)
class RefusalCard:
    refused_at: datetime
    in_doubt: bool
    by_recipient: bool
    goes_back: bool


def refusal_of(session: Session, parcel_id: UUID) -> RefusalCard | None:
    """None when it was not refused, was given out after all or has reached another end."""
    row = ParcelRow
    statement = select(
        row.door_refused_at,
        row.refusal_in_doubt,
        row.refused_by_recipient,
        _goes_back().label("goes_back"),
    ).where(
        row.id == parcel_id,
        row.door_refused_at.is_not(None),
        row.status.in_(["IN_TRANSIT", "AT_HUB", "EXPIRED", "RETURNING"]),
    )
    found = session.execute(within(statement, row, EVERY_PARCEL)).one_or_none()
    if found is None or found.door_refused_at is None:
        return None
    return RefusalCard(
        found.door_refused_at,
        found.refusal_in_doubt,
        found.refused_by_recipient,
        found.goes_back,
    )


def refused_since(session: Session, moment: datetime) -> Sequence[UUID]:
    """Refused with a reason and without a doubt, and nobody has planned the way back."""
    row, leg = ParcelRow, ParcelLegRow
    going_back = and_(
        leg.parcel_id == row.id, leg.kind == "RETURN", leg.status.in_(OPEN_LEG_STATUSES)
    )
    statement = select(row.id).where(
        row.refusal_reason.is_not(None),
        ~row.refusal_in_doubt,
        or_(row.door_refused_at <= moment, row.refused_by_recipient),
        row.status.in_(["IN_TRANSIT", "AT_HUB", "EXPIRED"]),
        ~within(select(leg.id), leg, going_back).exists(),
    )
    statement = statement.order_by(row.door_refused_at, row.id).limit(DUE_AT_ONCE)
    return session.scalars(within(statement, row, EVERY_PARCEL)).all()


def sealed_goods_of(session: Session, parcel_ids: Collection[UUID]) -> Mapping[UUID, SealedGoods]:
    """For whoever holds them, who must not let these be opened before they are paid."""
    row = ParcelRow
    statement = select(row.id, row.sealed_goods).where(
        row.id.in_(parcel_ids), row.sealed_goods.is_not(None)
    )
    found = session.execute(within(statement, row, EVERY_PARCEL))
    return {parcel_id: goods for parcel_id, goods in found}


def waiting_at(session: Session, location_id: UUID) -> Sequence[UUID]:
    """Parcels whose recipients have to collect them there, in the order in which to lock them."""
    row = ParcelRow
    statement = select(row.id).where(
        row.destination_location_id == location_id, row.status.in_(["AT_POINT", "IN_LOCKER"])
    )
    return session.scalars(within(statement.order_by(row.id), row, EVERY_PARCEL)).all()


def handing_over_to_recipient(session: Session, parcel_id: UUID) -> Holder | None:
    """Who has the parcel, while they may give it to its recipient."""
    row = ParcelRow
    wanted = select(row.holder_kind, row.holder_id).where(
        row.id == parcel_id, row.status.in_(["AT_POINT", "OUT_FOR_DELIVERY"])
    )
    found = session.execute(within(wanted, row, EVERY_PARCEL)).one_or_none()
    return Holder(found.holder_kind, str(found.holder_id)) if found else None


def planned_return(session: Session, parcel_id: UUID) -> PlannedReturn | None:
    """The newest way back that was planned, and who asked for it."""
    row = ParcelEventRow
    planned = and_(row.parcel_id == parcel_id, row.type == "ReturnPlanned")
    newest = select(row).order_by(row.parcel_version.desc(), row.ordinal.desc()).limit(1)
    event = session.scalars(within(newest, row, planned)).one_or_none()
    if event is None:
        return None
    reason = event.data.get("staff_reason")
    asked_by: Literal["SELLER", "OUR_STAFF"] | None = "OUR_STAFF" if reason else None
    if reason is None and "staff_reason" in event.data and event.actor_kind == "person":
        asked_by = "SELLER"
    return PlannedReturn(UUID(event.data["leg_id"]), event.actor_id, asked_by, reason)


def is_from_or_for(
    session: Session, parcel_id: UUID, sellers: Collection[UUID], phones: Collection[str]
) -> bool:
    """Whether one of these sellers sent it, or one of these numbers is its recipient's."""
    row = ParcelRow
    theirs = or_(row.organisation_id.in_(sellers), row.recipient_phone.in_(phones))
    statement = select(row.id).where(row.id == parcel_id, theirs)
    return session.scalar(within(statement, row, EVERY_PARCEL)) is not None


def recipient_contact(session: Session, parcel_id: UUID) -> tuple[str, Secret] | None:
    """The tracking number and the recipient's phone, for a message about this parcel."""
    wanted = select(ParcelRow.tracking_number, ParcelRow.recipient_phone)
    statement = within(wanted.where(ParcelRow.id == parcel_id), ParcelRow, EVERY_PARCEL)
    found = session.execute(statement).one_or_none()
    return (found.tracking_number, Secret(found.recipient_phone)) if found else None


class RecipientQueries:
    """A seller's saved recipients and the addresses they entered."""

    def __init__(self, session: Session, policy: ParcelPolicy, *, country: str) -> None:
        self._session = session
        self._policy = policy
        self._country = country

    def search_kind(self, search: str | None) -> SearchKind | None:
        return _recipient_search(search, self._country)[0] if search else None

    def page(self, actor: Actor, search: str | None, request: PageRequest) -> Page[RecipientCard]:
        scope = self._policy.read_recipients(actor)
        statement = within(select(SavedRecipientRow), SavedRecipientRow, scope)
        if search:
            statement = statement.where(_recipient_search(search, self._country)[1])
        page = fetch_page(
            self._session,
            statement,
            request,
            created_at=SavedRecipientRow.created_at,
            row_id=SavedRecipientRow.id,
        )
        return Page(self._cards(page.items, scope), page.next_cursor)

    def one(self, actor: Actor, recipient_id: UUID) -> RecipientCard:
        scope = self._policy.read_recipients(actor)
        found = select(SavedRecipientRow).where(SavedRecipientRow.id == recipient_id)
        found = _as_stored(within(found, SavedRecipientRow, scope))
        row = self._session.scalars(found).one_or_none()
        if row is None:
            raise NotFound("Saved recipient not found.")
        return self._cards([row], scope)[0]

    def address(self, actor: Actor, address_id: UUID) -> AddressCard:
        found = _address_cards(self._session, self._policy.book(actor), [address_id])
        if address_id not in found:
            raise NotFound("Address not found.")
        return found[address_id]

    def _cards(self, rows: Sequence[SavedRecipientRow], scope: Scope) -> list[RecipientCard]:
        addresses = _address_cards(self._session, scope, [row.address_id for row in rows])
        return [
            RecipientCard(
                id=row.id,
                organisation_id=row.organisation_id,
                version=row.version,
                created_at=row.created_at,
                name=row.name,
                phone=row.phone,
                email=row.email,
                address=addresses.get(row.address_id),
            )
            for row in rows
        ]


@dataclass(frozen=True)
class CollectionAddressCard:
    version: int
    updated_at: datetime
    address: AddressCard


class CollectionAddressQueries:
    def __init__(self, session: Session, policy: ParcelPolicy) -> None:
        self._session = session
        self._policy = policy

    def own(self, actor: Actor) -> CollectionAddressCard:
        scope = self._policy.book(actor)
        found = within(select(CollectionAddressRow), CollectionAddressRow, scope)
        row = self._session.scalars(_as_stored(found)).one_or_none()
        if row is None:
            raise NotFound("You have no collection address yet.")
        cards = _address_cards(self._session, scope, [row.address_id])
        return CollectionAddressCard(row.version, row.updated_at, cards[row.address_id])


@dataclass(frozen=True)
class SellerLimitsCard:
    """delivered_parcels stops at the number that is needed."""

    seller_id: UUID
    version: int
    parcels_per_day: int
    max_declared_value: Decimal
    in_good_standing_since: datetime | None
    delivered_parcels: int
    may_be_raised: bool


class SellerLimitQueries:
    def __init__(self, policy: ParcelPolicy, records: SellerRecords, rules: RulesOfSellers) -> None:
        self._policy = policy
        self._records = records
        self._rules = rules

    def one(self, actor: Actor, seller_id: UUID, now: datetime) -> SellerLimitsCard:
        self._policy.manage_seller_limits(actor)
        record = self._records.of(seller_id)
        if record is None:
            raise NotFound("Seller not found.")
        rules = self._rules.of(seller_id)
        return SellerLimitsCard(
            seller_id=seller_id,
            version=self._rules.limits_version(seller_id),
            parcels_per_day=rules.parcels_per_day,
            max_declared_value=rules.max_declared_value,
            in_good_standing_since=record.in_good_standing_since,
            delivered_parcels=record.delivered_parcels,
            may_be_raised=record.may_have_limits_raised(now),
        )


@dataclass(frozen=True)
class ParcelToTellAbout:
    """What a message about a parcel is made of, and where it goes."""

    id: UUID
    seller_id: UUID
    tracking_number: str
    phone: Secret
    status: str
    destination_kind: str
    destination_location_id: UUID | None
    goes_back: bool
    pickup_deadline: datetime | None
    time_stands_still: bool
    pay_on_delivery: Decimal
    currency: str
    is_sealed: bool
    is_discreet: bool
    was_refused: bool

    @property
    def is_with_the_seller(self) -> bool:
        return self.status in _NOT_LEFT

    @property
    def is_on_its_way(self) -> bool:
        return self.status in _ON_ITS_WAY and not self.goes_back

    @property
    def is_there(self) -> bool:
        return self.status in _THERE and not self.goes_back


_NOT_LEFT = ("BOOKED", "READY")
_ON_ITS_WAY = ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY")
_THERE = ("AT_POINT", "IN_LOCKER")


def _goes_back() -> ColumnElement[bool]:
    leg = ParcelLegRow
    planned = within(
        select(leg.id).where(leg.kind == "RETURN", leg.status.in_(sorted(OPEN_LEG_STATUSES))),
        leg,
        leg.parcel_id == ParcelRow.id,
    )
    return or_(ParcelRow.status.in_(("RETURNING", "RETURNED")), exists(planned))


def parcels_to_tell_about(
    session: Session, parcel_ids: Collection[UUID]
) -> dict[UUID, ParcelToTellAbout]:
    row = ParcelRow
    statement = select(
        row.id,
        row.organisation_id.label("organisation_id"),
        row.tracking_number,
        row.recipient_phone,
        row.status,
        row.destination_kind,
        row.destination_location_id,
        _goes_back().label("goes_back"),
        row.pickup_deadline,
        row.deadline_paused_since,
        row.cod_expected,
        row.currency,
        row.sealed_goods,
        row.is_discreet,
        row.refusal_reason,
    ).where(row.id.in_(parcel_ids))
    return {
        found.id: ParcelToTellAbout(
            id=found.id,
            seller_id=found.organisation_id,
            tracking_number=found.tracking_number,
            phone=Secret(found.recipient_phone),
            status=found.status,
            destination_kind=found.destination_kind,
            destination_location_id=found.destination_location_id,
            goes_back=found.goes_back,
            pickup_deadline=found.pickup_deadline,
            time_stands_still=found.deadline_paused_since is not None,
            pay_on_delivery=found.cod_expected,
            currency=found.currency,
            is_sealed=found.sealed_goods is not None,
            is_discreet=found.is_discreet,
            was_refused=found.refusal_reason is not None,
        )
        for found in session.execute(within(statement, row, EVERY_PARCEL))
    }


@dataclass(frozen=True)
class EndingWait:
    parcel_id: UUID
    seller_id: UUID
    deadline: datetime
    arrived_at: datetime


def waits_that_end(session: Session, now: datetime, until: datetime) -> list[EndingWait]:
    """Parcels at their place whose last moment to collect comes in between, and whose time does
    not stand still. The arrival is when the server heard of it."""
    row, event = ParcelRow, ParcelEventRow
    arrived = (
        within(
            select(func.max(event.created_at)).where(
                event.to_status.in_(_THERE), event.from_status.is_distinct_from(event.to_status)
            ),
            event,
            event.parcel_id == row.id,
        )
        .correlate(row)
        .scalar_subquery()
    )
    statement = (
        select(row.id, row.organisation_id, row.pickup_deadline, arrived)
        .where(
            row.status.in_(_THERE),
            row.pickup_deadline > now,
            row.pickup_deadline <= until,
            row.deadline_paused_since.is_(None),
            ~_goes_back(),
        )
        .order_by(row.pickup_deadline, row.id)
    )
    found = session.execute(within(statement, row, EVERY_PARCEL))
    return [EndingWait(*wait) for wait in found]


@dataclass(frozen=True)
class OnItsWay:
    parcel_id: UUID
    seller_id: UUID
    phone: Secret
    left_at: datetime
    is_out: bool


def parcels_on_their_way(session: Session, left_before: datetime) -> list[OnItsWay]:
    """To their recipients, with the moment they left the seller, by the clock of whoever took
    them."""
    row, event = ParcelRow, ParcelEventRow
    left = (
        within(
            select(func.min(event.occurred_at)).where(event.to_status.in_(_ON_ITS_WAY)),
            event,
            event.parcel_id == row.id,
        )
        .correlate(row)
        .scalar_subquery()
    )
    statement = (
        select(row.id, row.organisation_id, row.recipient_phone, left, row.status)
        .where(row.status.in_(_ON_ITS_WAY), left < left_before, ~_goes_back())
        .order_by(row.id)
    )
    found = session.execute(within(statement, row, EVERY_PARCEL))
    return [
        OnItsWay(parcel_id, seller_id, Secret(phone), left_at, status == "OUT_FOR_DELIVERY")
        for parcel_id, seller_id, phone, left_at, status in found
    ]


def phones_corrected_at(session: Session, parcel_ids: Collection[UUID]) -> dict[UUID, datetime]:
    """When the recipient's number was last corrected, for the parcels where it was."""
    row = ParcelEventRow
    theirs = and_(row.parcel_id.in_(parcel_ids), row.type == "RecipientPhoneCorrected")
    statement = within(select(row.parcel_id, func.max(row.occurred_at)), row, theirs)
    found = session.execute(statement.group_by(row.parcel_id))
    return {parcel_id: at for parcel_id, at in found}


@dataclass(frozen=True)
class ParcelNews:
    """One thing that happened. `place` is set when it happened at a place of ours."""

    type: str
    at: datetime
    from_status: str | None
    place: UUID | None
    reason: str | None
    unconfirmed: bool


@dataclass(frozen=True)
class RecipientParcel:
    """All that the recipient of a parcel may read of it. Left out on purpose: who else has a part
    in it, what it is worth, and every phone number."""

    seller_id: UUID
    tracking_number: str
    contents: str
    status: str
    goes_back: bool
    location_id: UUID | None
    address: AddressCard | None
    pay_on_delivery: Decimal
    currency: str
    sealed_goods: str | None
    is_discreet: bool
    pickup_deadline: datetime | None
    time_stands_still_since: datetime | None
    times_extended: int
    refusal_reason: str | None
    news: Sequence[ParcelNews]
    has_earlier_news: bool


def parcel_for_its_recipient(session: Session, parcel_id: UUID) -> RecipientParcel | None:
    """The caller has let this recipient in."""
    wanted = select(ParcelRow, _goes_back()).where(ParcelRow.id == parcel_id)
    found = session.execute(_as_stored(within(wanted, ParcelRow, EVERY_PARCEL))).one_or_none()
    if found is None:
        return None
    row, goes_back = found
    news, has_earlier = _news_of(session, row)
    addresses = _address_cards(session, EVERY_PARCEL, [row.destination_address_id])
    return RecipientParcel(
        seller_id=row.organisation_id,
        tracking_number=row.tracking_number,
        contents=row.contents,
        status=row.status,
        goes_back=goes_back,
        location_id=row.destination_location_id,
        address=addresses.get(row.destination_address_id),
        pay_on_delivery=row.cod_expected,
        currency=row.currency,
        sealed_goods=row.sealed_goods,
        is_discreet=row.is_discreet,
        pickup_deadline=row.pickup_deadline,
        time_stands_still_since=row.deadline_paused_since,
        times_extended=row.deadline_extensions,
        refusal_reason=row.refusal_reason,
        news=news,
        has_earlier_news=has_earlier,
    )


def _news_of(session: Session, row: ParcelRow) -> tuple[Sequence[ParcelNews], bool]:
    """Newest first, and nothing later than the row that was read. A hand-off and the state it led
    to are of one version."""
    event = ParcelEventRow
    newest = session.scalars(
        within(select(event), event, event.parcel_id == row.id)
        .where(event.parcel_version <= row.version)
        .order_by(event.parcel_version.desc(), event.ordinal.desc())
        .limit(MAX_HANDOFFS + 1)
    ).all()
    waiting = {handoff["handover_id"] for handoff in row.unconfirmed_handoffs}
    unconfirmed = {
        found.parcel_version
        for found in newest
        if found.type == "CustodyChanged" and found.data["handover_id"] in waiting
    }
    news = [
        ParcelNews(
            type=found.type,
            at=min(found.occurred_at, found.created_at),
            from_status=found.from_status,
            place=UUID(found.data["location_id"]) if found.data.get("location_id") else None,
            reason=found.data.get("reason"),
            unconfirmed=found.parcel_version in unconfirmed,
        )
        for found in newest[:MAX_HANDOFFS]
    ]
    return news, len(newest) > MAX_HANDOFFS


def was_refused_early(session: Session, parcel_id: UUID) -> bool:
    """By its recipient, before it left the seller."""
    row = ParcelEventRow
    mine = and_(row.parcel_id == parcel_id, row.type == "ParcelRefusedBeforeDispatch")
    return session.scalar(within(select(row.id), row, mine).limit(1)) is not None
