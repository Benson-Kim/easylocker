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
    Parties,
    PaymentStandings,
    PlannedReturn,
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
        *,
        country: str,
        attempt_limit: int,
    ) -> None:
        self._session = session
        self._payments = payments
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
            and self._grounds(actor, row, legs, destination).reason() is not None,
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


EVERY_PARCEL = Scope.all_organisations()
MOVING = ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "RETURNING")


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


def refused_since(session: Session, moment: datetime) -> Sequence[UUID]:
    """Refused with a reason, and nobody has planned the way back."""
    row, leg = ParcelRow, ParcelLegRow
    going_back = and_(
        leg.parcel_id == row.id, leg.kind == "RETURN", leg.status.in_(OPEN_LEG_STATUSES)
    )
    statement = select(row.id).where(
        row.refusal_reason.is_not(None),
        row.door_refused_at <= moment,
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
