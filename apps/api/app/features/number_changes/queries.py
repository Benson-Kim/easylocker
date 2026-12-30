from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.orm import Session

from app.features.number_changes.domain.change import NO_CODE_MEANWHILE, OPEN, ChangeStatus
from app.features.number_changes.policy import NumberChangePolicy
from app.features.number_changes.tables import NumberChangeRow
from app.shared.errors import NotFound
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.standing import NamesOf
from app.shared.tenancy import within

EVERYWHERE = Scope.all_organisations()
LOOKED_BACK = timedelta(days=30)
MOST_FOR_A_PARCEL = 50


@dataclass(frozen=True)
class CountsBesides:
    """What a second person should know about others like it. Each leaves this one out."""

    of_this_parcel: int
    written_by_this_person: int
    to_this_number: int


@dataclass(frozen=True)
class ChangeCard:
    """Names and notes of our own people are left out for a seller. It never holds a number."""

    id: UUID
    version: int
    parcel_id: UUID
    because: str
    evidence: str | None = field(repr=False)
    by_seller: bool
    written_by: UUID | None
    written_by_name: str | None
    status: str
    created_at: datetime
    seller_agreed_at: datetime | None
    started_at: datetime | None
    takes_effect_at: datetime | None
    first_person_name: str | None
    second_person_name: str | None
    objected_by: str | None
    objected_at: datetime | None
    decided_at: datetime | None
    decided_by_name: str | None
    note: str | None = field(repr=False)
    ended_at: datetime | None
    alone: bool
    late_at: datetime | None
    besides: CountsBesides | None


@dataclass(frozen=True)
class BothNumbers:
    parcel_id: UUID
    now: str = field(repr=False)
    asked_for: str = field(repr=False)


class NumberChangeQueries:
    def __init__(
        self, session: Session, policy: NumberChangePolicy, names_of: NamesOf, now: datetime
    ) -> None:
        self._session = session
        self._policy = policy
        self._names_of = names_of
        self._now = now

    def one(self, actor: Actor, change_id: UUID) -> ChangeCard:
        return self._cards(actor, [self._row(actor, change_id)], counted=True)[0]

    def of_parcel(self, actor: Actor, parcel_id: UUID) -> list[ChangeCard]:
        """Newest first."""
        statement = (
            within(select(NumberChangeRow), NumberChangeRow, self._policy.read(actor))
            .where(NumberChangeRow.parcel_id == parcel_id)
            .order_by(NumberChangeRow.created_at.desc(), NumberChangeRow.id)
            .limit(MOST_FOR_A_PARCEL)
        )
        return self._cards(actor, list(self._session.scalars(statement)), counted=False)

    def numbers(self, actor: Actor, change_id: UUID) -> BothNumbers:
        self._policy.decide(actor)
        row = self._row(actor, change_id)
        return BothNumbers(row.parcel_id, row.from_phone, row.to_phone)

    def _row(self, actor: Actor, change_id: UUID) -> NumberChangeRow:
        reach = self._policy.read(actor)
        statement = within(select(NumberChangeRow), NumberChangeRow, reach).where(
            NumberChangeRow.id == change_id
        )
        fresh = statement.execution_options(populate_existing=True)
        row: NumberChangeRow | None = self._session.scalars(fresh).one_or_none()
        if row is None:
            raise NotFound("There is no such change.")
        return row

    def _cards(
        self, actor: Actor, rows: Sequence[NumberChangeRow], *, counted: bool
    ) -> list[ChangeCard]:
        for_staff = self._policy.is_staff(actor)
        people = [
            one
            for row in rows
            for one in (row.written_by, row.first_person, row.second_person, row.decided_by)
            if one is not None
        ]
        names = self._names_of(self._session, people) if for_staff else {}
        return [
            _card(
                row,
                names,
                self._besides(row) if for_staff and counted else None,
                for_staff=for_staff,
            )
            for row in rows
        ]

    def _besides(self, row: NumberChangeRow) -> CountsBesides:
        since = NumberChangeRow.created_at >= self._now - LOOKED_BACK
        return CountsBesides(
            self._count(row, NumberChangeRow.parcel_id == row.parcel_id),
            self._count(row, and_(NumberChangeRow.written_by == row.written_by, since)),
            self._count(row, and_(NumberChangeRow.to_phone == row.to_phone, since)),
        )

    def _count(self, row: NumberChangeRow, wanted: ColumnElement[bool]) -> int:
        statement = within(
            select(func.count()).select_from(NumberChangeRow), NumberChangeRow, EVERYWHERE
        )
        return self._session.scalar(statement.where(wanted, NumberChangeRow.id != row.id)) or 0


def _card(
    row: NumberChangeRow,
    names: Mapping[UUID, str],
    besides: CountsBesides | None,
    *,
    for_staff: bool,
) -> ChangeCard:
    def name(person: UUID | None) -> str | None:
        return names.get(person) if person else None

    return ChangeCard(
        id=row.id,
        version=row.version,
        parcel_id=row.parcel_id,
        because=row.because,
        evidence=row.evidence if for_staff or row.by_seller else None,
        by_seller=row.by_seller,
        written_by=row.written_by if for_staff else None,
        written_by_name=name(row.written_by),
        status=row.status,
        created_at=row.created_at,
        seller_agreed_at=row.seller_agreed_at,
        started_at=row.started_at,
        takes_effect_at=row.takes_effect_at,
        first_person_name=name(row.first_person),
        second_person_name=name(row.second_person),
        objected_by=row.objected_by,
        objected_at=row.objected_at,
        decided_at=row.decided_at,
        decided_by_name=name(row.decided_by),
        note=row.note if for_staff else None,
        ended_at=row.ended_at,
        alone=row.alone,
        late_at=row.late_at,
        besides=besides,
    )


def changes_to_look_at(session: Session, after: UUID | None, limit: int) -> list[UUID]:
    """Every one that is open, in the order of their ids: a parcel can end at any time."""
    row = NumberChangeRow
    statement = within(select(row.id), row, EVERYWHERE).where(
        row.status.in_([status.value for status in OPEN])
    )
    if after is not None:
        statement = statement.where(row.id > after)
    return list(session.scalars(statement.order_by(row.id).limit(limit)))


def without_a_code_since(session: Session, parcel_ids: Collection[UUID]) -> dict[UUID, datetime]:
    """The parcels whose number is in doubt, and from when on. None of them has a code."""
    row = NumberChangeRow
    since = func.coalesce(row.started_at, row.late_at)
    was_late = and_(row.status == ChangeStatus.WRITTEN.value, row.late_at.is_not(None))
    in_doubt = or_(row.status.in_([status.value for status in NO_CODE_MEANWHILE]), was_late)
    statement = within(select(row.parcel_id, since), row, EVERYWHERE).where(
        row.parcel_id.in_(parcel_ids), in_doubt
    )
    return {parcel_id: at for parcel_id, at in session.execute(statement) if at is not None}


@dataclass(frozen=True)
class ChangeOnItsWay:
    takes_effect_at: datetime
    is_objected: bool


def change_on_its_way(session: Session, parcel_id: UUID) -> ChangeOnItsWay | None:
    row = NumberChangeRow
    statement = within(select(row.takes_effect_at, row.status), row, EVERYWHERE).where(
        row.parcel_id == parcel_id,
        row.status.in_([status.value for status in NO_CODE_MEANWHILE]),
    )
    found = session.execute(statement).one_or_none()
    if found is None or found.takes_effect_at is None:
        return None
    return ChangeOnItsWay(found.takes_effect_at, found.status == ChangeStatus.OBJECTED.value)


def number_changed_at(session: Session, parcel_ids: Collection[UUID]) -> dict[UUID, datetime]:
    """When two people last gave the parcel another number. Its earlier codes were for a phone it
    does not have any more."""
    row = NumberChangeRow
    statement = within(select(row.parcel_id, func.max(row.ended_at)), row, EVERYWHERE).where(
        row.parcel_id.in_(parcel_ids),
        row.status == ChangeStatus.DONE.value,
        row.started_at.is_not(None),
    )
    found = session.execute(statement.group_by(row.parcel_id))
    return {parcel_id: at for parcel_id, at in found if at is not None}


@dataclass(frozen=True)
class WaitsForStaff:
    """`written` waits until somebody takes up what a seller asked for."""

    is_asked: bool
    is_objected: bool


def waits_for_staff(session: Session, parcel_id: UUID) -> WaitsForStaff:
    row = NumberChangeRow
    statement = within(select(row.status, row.by_seller), row, EVERYWHERE).where(
        row.parcel_id == parcel_id, row.status.in_([status.value for status in OPEN])
    )
    found = session.execute(statement).one_or_none()
    status = found.status if found else None
    return WaitsForStaff(
        is_asked=bool(found and found.by_seller) and status == ChangeStatus.WRITTEN.value,
        is_objected=status == ChangeStatus.OBJECTED.value,
    )


def seller_to_ask(session: Session, change_id: UUID) -> tuple[UUID, UUID] | None:
    """The parcel and the seller, while the seller still has to say yes."""
    row = NumberChangeRow
    statement = within(select(row.parcel_id, row.organisation_id), row, EVERYWHERE).where(
        row.id == change_id,
        row.status == ChangeStatus.WRITTEN.value,
        row.seller_agreed_at.is_(None),
    )
    found = session.execute(statement).one_or_none()
    return (found.parcel_id, found.organisation_id) if found else None


def last_change_of(session: Session, parcel_id: UUID) -> UUID | None:
    """The newest one that gave the parcel another number once it had left. What its seller put
    right before is nobody's but theirs: whoever has a mistyped number never had a parcel."""
    row = NumberChangeRow
    newest = (
        select(row.id)
        .where(
            row.parcel_id == parcel_id,
            row.status == ChangeStatus.DONE.value,
            row.started_at.is_not(None),
        )
        .order_by(row.ended_at.desc())
        .limit(1)
    )
    found: UUID | None = session.scalar(within(newest, row, Scope.all_organisations()))
    return found


def parcel_of_change(session: Session, change_id: UUID) -> UUID | None:
    row = NumberChangeRow
    statement = select(row.parcel_id).where(row.id == change_id)
    found: UUID | None = session.scalar(within(statement, row, Scope.all_organisations()))
    return found


def phone_before(session: Session, change_id: UUID) -> Secret | None:
    row = NumberChangeRow
    statement = select(row.from_phone).where(row.id == change_id)
    found: str | None = session.scalar(within(statement, row, Scope.all_organisations()))
    return Secret(found) if found else None
