from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from uuid import UUID

from sqlalchemy import ColumnElement, and_, func, literal, or_, select, true, tuple_
from sqlalchemy.orm import Session

from app.features.holds.domain.hold import IN_FORCE, OPEN, Held, HoldScope, HoldStatus
from app.features.holds.policy import HoldPolicy
from app.features.holds.ports import Labels
from app.features.holds.tables import HoldNoteRow, HoldRow
from app.shared.errors import NotFound
from app.shared.pagination import PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.standing import NamesOf
from app.shared.tenancy import within

__all__ = ["Held", "HoldScope"]

STOPS = [status.value for status in IN_FORCE]


@dataclass(frozen=True)
class HeldStanding:
    """since is when it stopped, and by says what is on hold: this parcel, its seller, the place
    where it lies, or everything. owes_time: it goes on, and its recipient was not given the time
    back yet."""

    since: datetime | None = None
    owes_time: bool = False
    by: tuple[HoldScope, ...] = ()


MOVES = HeldStanding()


def standings_of(session: Session, parcels: Collection[Held]) -> Mapping[UUID, HeldStanding]:
    """Those left out move. There are few holds at a time, so all of them are read at once."""
    unsettled = and_(HoldRow.status == HoldStatus.LIFTED.value, HoldRow.settled_at.is_(None))
    statement = select(HoldRow.scope, HoldRow.subject_id, HoldRow.status, HoldRow.in_force_since)
    now_or_lately = or_(HoldRow.status.in_(STOPS), unsettled)
    rows = session.execute(within(statement, HoldRow, now_or_lately)).all()
    found = {}
    for parcel in parcels if rows else ():
        named = {(scope.value, subject) for scope, subject in _names_of(parcel)}
        mine = [row for row in rows if (row.scope, row.subject_id) in named]
        stops = [row for row in mine if row.status != HoldStatus.LIFTED.value]
        if mine:
            found[parcel.parcel_id] = HeldStanding(
                min((row.in_force_since for row in stops), default=None),
                owes_time=len(stops) < len(mine),
                by=tuple(HoldScope(row.scope) for row in stops),
            )
    return found


def counts_until(session: Session, parcel: Held, hold: HoldRow) -> datetime | None:
    """Where the time that this hold cost a parcel ends. The rest counts for the hold that ends
    after it, so that nobody is given the same days twice."""
    if hold.in_force_since is None or hold.ended_at is None:
        return hold.ended_at
    other = HoldRow
    ends_later = or_(
        other.status.in_(STOPS),
        tuple_(other.ended_at, other.id) > tuple_(literal(hold.ended_at), literal(hold.id)),
    )
    about = or_(
        *(
            and_(other.scope == scope.value, other.subject_id == subject)
            for scope, subject in _names_of(parcel)
            if subject is not None
        ),
        other.scope == HoldScope.EVERYTHING.value,
    )
    statement = select(func.min(other.in_force_since))
    wanted = and_(other.id != hold.id, other.in_force_since.is_not(None), ends_later, about)
    next_since = session.scalar(within(statement, other, wanted))
    return min(hold.ended_at, next_since or hold.ended_at)


def _names_of(parcel: Held) -> tuple[tuple[HoldScope, UUID | None], ...]:
    return (
        (HoldScope.PARCEL, parcel.parcel_id),
        (HoldScope.SELLER, parcel.seller_id),
        (HoldScope.PLACE, parcel.place_id),
        (HoldScope.EVERYTHING, None),
    )


def standing_of(session: Session, parcel: Held) -> HeldStanding:
    return standings_of(session, [parcel]).get(parcel.parcel_id, MOVES)


def seller_is_on_hold(session: Session, seller_id: UUID) -> bool:
    """Or everybody is."""
    theirs = and_(HoldRow.scope == HoldScope.SELLER.value, HoldRow.subject_id == seller_id)
    return _any(session, or_(theirs, HoldRow.scope == HoldScope.EVERYTHING.value))


def _any(session: Session, wanted: ColumnElement[bool]) -> bool:
    statement = select(HoldRow.id).where(HoldRow.status.in_(STOPS)).limit(1)
    return session.scalar(within(statement, HoldRow, wanted)) is not None


class HoldState(str, Enum):
    """WAITING needs a second person: for the hold, or to end it. OVERDUE was not looked at in
    time."""

    OPEN = "open"
    WAITING = "waiting"
    OVERDUE = "overdue"
    OVER = "over"


@dataclass(frozen=True)
class HoldFilter:
    state: HoldState | None = None
    scope: HoldScope | None = None
    subject_id: UUID | None = None


@dataclass(frozen=True)
class HoldNote:
    step: str
    at: datetime
    by: UUID
    by_name: str | None
    text: str = field(repr=False)


@dataclass(frozen=True)
class HoldCard:
    row: HoldRow
    names: Mapping[UUID, str]
    label: str | None
    notes: Sequence[HoldNote] = ()

    def name_of(self, person_id: UUID | None) -> str | None:
        return self.names.get(person_id) if person_id else None


@dataclass(frozen=True)
class HoldCards:
    items: Sequence[HoldCard]
    next_cursor: str | None


class HoldQueries:
    def __init__(
        self, session: Session, policy: HoldPolicy, names_of: NamesOf, labels: Labels
    ) -> None:
        self._session = session
        self._labels = labels
        self._policy = policy
        self._names_of = names_of

    def page(
        self,
        actor: Actor,
        wanted: HoldFilter,
        request: PageRequest,
        now: datetime,
        parcel_id: UUID | None = None,
    ) -> HoldCards:
        self._policy.manage(actor)
        row = HoldRow
        statement = within(select(row), row, true())
        if wanted.state:
            statement = statement.where(_is(wanted.state, now))
        if wanted.scope:
            statement = statement.where(row.scope == wanted.scope.value)
        if wanted.subject_id:
            statement = statement.where(row.subject_id == wanted.subject_id)
        if parcel_id is not None:
            covered = self._labels.parcel(parcel_id)
            if covered is None:
                raise NotFound("Parcel not found.")
            statement = statement.where(_covers(covered))
        found = fetch_page(
            self._session, statement, request, created_at=row.created_at, row_id=row.id
        )
        return HoldCards(self._cards(found.items), found.next_cursor)

    def _cards(self, rows: Sequence[HoldRow]) -> list[HoldCard]:
        people = {
            person
            for row in rows
            for person in (row.placed_by, row.agreed_by, row.way_out_asked_by, row.ended_by)
        }
        names = self._names_of(self._session, [one for one in people if one is not None])
        subjects = [(HoldScope(row.scope), row.subject_id) for row in rows if row.subject_id]
        labels = self._labels.of(subjects)
        return [
            HoldCard(row, names, labels.get(row.subject_id) if row.subject_id else None)
            for row in rows
        ]

    def one(self, actor: Actor, hold_id: UUID) -> HoldCard:
        self._policy.manage(actor)
        statement = within(select(HoldRow), HoldRow, HoldRow.id == hold_id)
        row = self._session.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Hold not found.")
        [card] = self._cards([row])
        note = HoldNoteRow
        steps = self._session.scalars(
            within(select(note), note, note.hold_id == hold_id).order_by(note.hold_version)
        ).all()
        names = self._names_of(self._session, {step.by for step in steps})
        notes = [
            HoldNote(step.step, step.created_at, step.by, names.get(step.by), step.text)
            for step in steps
        ]
        return replace(card, notes=notes)


def _is(state: HoldState, now: datetime) -> ColumnElement[bool]:
    row = HoldRow
    still_open = row.status.in_([status.value for status in OPEN])
    if state is HoldState.OPEN:
        return still_open
    if state is HoldState.OVER:
        return ~still_open
    if state is HoldState.OVERDUE:
        return and_(row.status.in_(STOPS), row.due_at <= now)
    second = row.status.in_([HoldStatus.ASKED.value, HoldStatus.PLACED.value])
    asked_to_end = and_(row.status == HoldStatus.AGREED.value, row.way_out.is_not(None))
    return or_(second, asked_to_end)


def _covers(parcel: Held) -> ColumnElement[bool]:
    row = HoldRow
    return or_(
        and_(row.scope == HoldScope.PARCEL.value, row.subject_id == parcel.parcel_id),
        and_(row.scope == HoldScope.SELLER.value, row.subject_id == parcel.seller_id),
        and_(row.scope == HoldScope.PLACE.value, row.subject_id == parcel.place_id),
        row.scope == HoldScope.EVERYTHING.value,
    )
