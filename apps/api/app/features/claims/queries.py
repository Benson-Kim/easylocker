from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.features.claims.domain.kinds import ClaimStatus, Part, Side
from app.features.claims.policy import ClaimPolicy
from app.features.claims.ports import Answering, ParcelsShown
from app.features.claims.tables import ClaimNoteRow, ClaimPaymentRow, ClaimRow
from app.shared.errors import NotFound
from app.shared.pagination import PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within

EVERYWHERE = Scope.all_organisations()
KENYA = ZoneInfo("Africa/Nairobi")
OFTEN_WITHIN = timedelta(days=180)
SATURDAY = 5
ENDED = [ClaimStatus.REFUSED.value, ClaimStatus.PAID.value, ClaimStatus.CLOSED.value]


@dataclass(frozen=True)
class ClaimFilter:
    status: ClaimStatus | None = None
    parcel_id: UUID | None = None
    incident_id: UUID | None = None
    is_overdue: bool = False
    wants_a_look: bool = False


@dataclass(frozen=True)
class Payable:
    """left is what is still to be paid, of each part. deciders are the people who may not pay."""

    claim_id: UUID
    parcel_id: UUID
    seller_id: UUID
    currency: str
    left: Mapping[Part, Decimal]
    deciders: frozenset[UUID]
    told_at: datetime
    opened_at: datetime
    pay_by: datetime | None


@dataclass(frozen=True)
class ClaimCard:
    row: ClaimRow
    tracking_number: str | None
    paid: Sequence[ClaimPaymentRow]
    names: Mapping[UUID, str]

    def name_of(self, person_id: UUID | None) -> str | None:
        return self.names.get(person_id) if person_id else None


@dataclass(frozen=True)
class ForWhoDecides:
    """earlier claims are a sign for a person, and no reason to refuse by themselves."""

    answers: Answering
    is_in_doubt: bool
    last_record_at: datetime | None
    counts_as_lost: bool
    earlier_of_seller: int
    earlier_of_recipient: int


@dataclass(frozen=True)
class WholeClaim:
    card: ClaimCard
    notes: Sequence[ClaimNoteRow]
    writers: Mapping[UUID, str]
    more: ForWhoDecides


def payable(session: Session, claim_id: UUID, *, is_in_doubt: bool) -> Payable | None:
    """From the present state, so ask again in the moment the money is sent. None when nothing may
    be paid: not decided, paid already, on hold, or while somebody objects."""
    row = session.scalars(
        within(select(ClaimRow), ClaimRow, EVERYWHERE)
        .where(ClaimRow.id == claim_id)
        .execution_options(populate_existing=True)
    ).one_or_none()
    if row is None or row.status != ClaimStatus.APPROVED.value or is_in_doubt:
        return None
    done = {one.part for one in _payments(session, [row.id])}
    amounts = {Part.GOODS: row.goods, Part.PRICE: row.price}
    left = {part: one for part, one in amounts.items() if one and part.value not in done}
    if not left:
        return None
    people = (*row.had_a_part, row.prepared_by, row.decided_by, row.second_by)
    return Payable(
        row.id,
        row.parcel_id,
        row.organisation_id,
        row.currency,
        left,
        frozenset(person for person in people if person),
        row.told_at,
        row.created_at,
        row.pay_by,
    )


def parcel_of_claim(session: Session, claim_id: UUID) -> UUID | None:
    statement = select(ClaimRow.parcel_id).where(ClaimRow.id == claim_id)
    found: UUID | None = session.scalar(within(statement, ClaimRow, EVERYWHERE))
    return found


def lost_since(last_record: datetime, working_days: int) -> date:
    """The day from which a parcel without a record counts as lost. Saturdays and Sundays do not
    count. Public holidays do, because nobody keeps a list of them yet."""
    day, left = last_record.astimezone(KENYA).date(), working_days
    while left:
        day += timedelta(days=1)
        left -= day.weekday() < SATURDAY
    return day


def _payments(session: Session, claims: Sequence[UUID]) -> Sequence[ClaimPaymentRow]:
    row = ClaimPaymentRow
    its = within(select(row), row, row.claim_id.in_(claims))
    return session.scalars(its.order_by(row.created_at, row.id)).all()


class ClaimQueries:
    def __init__(
        self,
        session: Session,
        policy: ClaimPolicy,
        names_of: NamesOf,
        parcels: ParcelsShown,
        lost_after: int,
        now: datetime,
    ) -> None:
        self._session = session
        self._policy = policy
        self._names_of = names_of
        self._parcels = parcels
        self._lost_after = lost_after
        self._now = now

    def permit(self, actor: Actor) -> None:
        """Whoever changes a claim of ours reads it as well."""
        self._policy.read_all(actor)

    def page(
        self, actor: Actor, wanted: ClaimFilter, request: PageRequest
    ) -> tuple[Sequence[ClaimCard], str | None]:
        row = ClaimRow
        statement = within(select(row), row, self._policy.read(actor))
        if wanted.status:
            statement = statement.where(row.status == wanted.status.value)
        if wanted.parcel_id:
            statement = statement.where(row.parcel_id == wanted.parcel_id)
        if wanted.incident_id:
            statement = statement.where(row.incident_id == wanted.incident_id)
        if wanted.is_overdue:
            statement = statement.where(row.due_at <= self._now, row.status.not_in(ENDED))
        if wanted.wants_a_look:
            statement = statement.where(row.look_because.is_not(None))
        page = fetch_page(
            self._session, statement, request, created_at=row.created_at, row_id=row.id
        )
        return self._cards(page.items), page.next_cursor

    def one(self, actor: Actor, claim_id: UUID) -> ClaimCard:
        statement = select(ClaimRow).where(ClaimRow.id == claim_id)
        found = within(statement, ClaimRow, self._policy.read(actor))
        row = self._session.scalars(found.execution_options(populate_existing=True)).one_or_none()
        if row is None:
            raise NotFound("Claim not found.")
        return self._cards([row])[0]

    def whole(self, actor: Actor, claim_id: UUID) -> WholeClaim:
        """For our own staff only."""
        card, note = self.one(actor, claim_id), ClaimNoteRow
        its = within(select(note), note, note.claim_id == claim_id)
        notes = self._session.scalars(its.order_by(note.created_at, note.id)).all()
        writers = self._names_of(self._session, [one.by for one in notes if one.by])
        return WholeClaim(card, notes, writers, self._more(card.row))

    def _more(self, row: ClaimRow) -> ForWhoDecides:
        last = self._parcels.last_record_at(row.parcel_id)
        today = self._now.astimezone(KENYA).date()
        since = self._now - OFTEN_WITHIN
        others = self._parcels.of_same_recipient(row.parcel_id, since)
        recent = select(func.count(ClaimRow.id)).where(
            ClaimRow.id != row.id,
            ClaimRow.created_at >= since,
            ClaimRow.told_by != Side.SYSTEM.value,
        )
        return ForWhoDecides(
            answers=self._parcels.who_answers(row.parcel_id),
            is_in_doubt=self._parcels.is_in_doubt(row.parcel_id),
            last_record_at=last,
            counts_as_lost=last is not None and lost_since(last, self._lost_after) <= today,
            earlier_of_seller=self._count(
                recent.where(ClaimRow.organisation_id == row.organisation_id)
            ),
            earlier_of_recipient=self._count(recent.where(ClaimRow.parcel_id.in_(others))),
        )

    def _count(self, statement: Select[tuple[int]]) -> int:
        return self._session.scalar(within(statement, ClaimRow, EVERYWHERE)) or 0

    def _cards(self, rows: Sequence[ClaimRow]) -> list[ClaimCard]:
        numbers = self._parcels.numbers([row.parcel_id for row in rows])
        paid = _payments(self._session, [row.id for row in rows])
        people = [
            *(one for row in rows for one in (row.prepared_by, row.decided_by, row.second_by)),
            *(one.paid_by for one in paid),
        ]
        names = self._names_of(self._session, {person for person in people if person})
        return [
            ClaimCard(
                row,
                numbers.get(row.parcel_id),
                [one for one in paid if one.claim_id == row.id],
                names,
            )
            for row in rows
        ]
