from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.orm import Session

from app.features.custody.domain.exception import ExceptionKind, ExceptionStatus
from app.features.custody.domain.objection import (
    HOLDER_OBJECTS,
    RECIPIENT_OBJECTS,
    SELLER_DID_NOT_ASK,
    Answer,
)
from app.features.custody.domain.our_word import Said
from app.features.custody.domain.outcome import UNKNOWN_PARCEL
from app.features.custody.policy import CustodyPolicy
from app.features.custody.ports import HolderNames, KnownHolders, NamedHolder
from app.features.custody.tables import (
    CustodyCorrectionRow,
    CustodyExceptionRow,
    DeliveredByOurWordRow,
    DeviceEventOutcomeRow,
    DeviceEventRow,
    StrayEventRow,
    TaskNoteRow,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.standing import NamesOf
from app.shared.tenancy import within
from easylocker_rules import Holder
from easylocker_rules.errors import InvalidRuleInputError

EVERYWHERE = Scope.all_organisations()
KEPT_BACK = frozenset({"paper_code"})
"""A code printed on paper still works until its parcel is keyed in."""


class ExceptionOrder(str, Enum):
    NEWEST = "newest"
    OLDEST = "oldest"
    DUE = "due"


@dataclass(frozen=True)
class ExceptionFilter:
    status: ExceptionStatus | None = None
    kind: ExceptionKind | None = None
    device_id: UUID | None = None
    parcel_id: UUID | None = None
    order: ExceptionOrder = ExceptionOrder.NEWEST
    reviewer_id: UUID | None = None
    nobody_on_it: bool = False


@dataclass(frozen=True)
class ReportedEvent:
    """An event behind an exception. facts is what the device said, without any code."""

    id: UUID
    device_id: UUID
    sequence: int | None
    kind: str | None
    state: str
    reason: str | None
    flags: Sequence[str]
    occurred_at: datetime | None
    received_at: datetime
    facts: Mapping[str, Any] | None


@dataclass(frozen=True)
class ExceptionDetail:
    exception: "TaskCard"
    events: Sequence[ReportedEvent]
    holders: Sequence[NamedHolder]
    notes: Sequence["NoteCard"]

    def __getattr__(self, name: str) -> Any:
        return getattr(self.exception, name)


@dataclass(frozen=True)
class CorrectionDetail:
    correction: CustodyCorrectionRow
    holders: Sequence[NamedHolder]
    taker_has_no_device: bool

    def __getattr__(self, name: str) -> Any:
        return getattr(self.correction, name)


def _holders_in(events: Sequence[ReportedEvent]) -> list[Holder]:
    """What a device said may be anything, so only what looks like a holder is taken."""
    found = []
    for event in events:
        for side in ("from_holder", "to_holder"):
            said = (event.facts or {}).get(side)
            if not isinstance(said, Mapping):
                continue
            try:
                holder = Holder(said["kind"], said["id"])
                holder.require_known_kind()
                UUID(holder.id)
            except (InvalidRuleInputError, KeyError, TypeError, ValueError, AttributeError):
                continue
            found.append(holder)
    return found


DECIDED_ANYWAY = timedelta(hours=24)
"""Tasks about records that do not agree have no last day. In the order of due times they stand
where they would with this one, so that none waits for ever behind those that have."""


def _raised_at(task: Any) -> datetime:
    at: datetime = task.created_at
    return at


def _due(row: Any) -> Any:
    return func.coalesce(row.due_at, row.created_at + DECIDED_ANYWAY)


def _due_of(task: Any) -> datetime:
    due_at: datetime | None = task.due_at
    return due_at or task.created_at + DECIDED_ANYWAY


@dataclass(frozen=True)
class TaskCard:
    exception: CustodyExceptionRow
    reviewer_name: str | None
    resolved_by_name: str | None

    def __getattr__(self, name: str) -> Any:
        return getattr(self.exception, name)


@dataclass(frozen=True)
class NoteCard:
    kind: str
    text: str = field(repr=False)
    by_name: str | None
    to_name: str | None
    created_at: datetime


@dataclass(frozen=True)
class TaskCount:
    """One line for each kind in each status that is not over."""

    status: str
    kind: str
    count: int
    overdue: int
    mine: int
    nobody_on_it: int
    oldest_at: datetime
    next_due_at: datetime | None


@dataclass(frozen=True)
class Colleague:
    id: UUID
    name: str
    tasks: int


@dataclass(frozen=True)
class NamedPerson:
    id: UUID
    name: str | None


@dataclass(frozen=True)
class NamedOurWord:
    """A delivery that stands on our word, for our own staff."""

    correction_id: UUID | None
    giver_kind: str
    giver_id: UUID
    people: Sequence[NamedPerson]
    written_at: datetime
    object_until: datetime
    objected: Said | None
    objected_at: datetime | None
    undone_at: datetime | None
    answer: Answer | None


@dataclass(frozen=True)
class OurWordOnParcel:
    word: NamedOurWord | None
    may_still_change: bool


class ExceptionQueries:
    def __init__(
        self,
        session: Session,
        policy: CustodyPolicy,
        names: HolderNames,
        holders: KnownHolders,
        names_of: NamesOf,
    ) -> None:
        self._session = session
        self._names_of = names_of
        self._policy = policy
        self._names = names
        self._holders = holders

    def page(self, actor: Actor, wanted: ExceptionFilter, request: PageRequest) -> Page[TaskCard]:
        self._policy.read_exceptions(actor)
        row = CustodyExceptionRow
        statement = within(select(row), row, EVERYWHERE)
        if wanted.status:
            statement = statement.where(row.status == wanted.status.value)
        if wanted.kind:
            statement = statement.where(row.kind == wanted.kind.value)
        if wanted.device_id:
            statement = statement.where(row.device_id == wanted.device_id)
        if wanted.parcel_id:
            statement = statement.where(row.parcel_id == wanted.parcel_id)
        if wanted.reviewer_id:
            statement = statement.where(row.reviewer_id == wanted.reviewer_id)
        if wanted.nobody_on_it:
            statement = statement.where(row.reviewer_id.is_(None))
        is_by_due = wanted.order is ExceptionOrder.DUE
        page = fetch_page(
            self._session,
            statement,
            request,
            created_at=_due(row) if is_by_due else row.created_at,
            row_id=row.id,
            oldest_first=wanted.order is not ExceptionOrder.NEWEST,
            moment_of=_due_of if is_by_due else _raised_at,
        )
        return Page(self._cards(page.items), page.next_cursor)

    def counts(self, actor: Actor, now: datetime) -> list[TaskCount]:
        """Of every task that is not over, however many there are."""
        self._policy.read_exceptions(actor)
        row, count = CustodyExceptionRow, func.count()
        statement = (
            within(
                select(
                    row.status,
                    row.kind,
                    count.label("count"),
                    count.filter(row.due_at <= now).label("overdue"),
                    count.filter(row.reviewer_id == actor.id).label("mine"),
                    count.filter(row.reviewer_id.is_(None)).label("nobody_on_it"),
                    func.min(row.created_at).label("oldest_at"),
                    func.min(row.due_at).label("next_due_at"),
                ),
                row,
                EVERYWHERE,
            )
            .where(row.status != ExceptionStatus.RESOLVED.value)
            .group_by(row.status, row.kind)
            .order_by(row.status, row.kind)
        )
        return [TaskCount(**line._mapping) for line in self._session.execute(statement)]

    def colleagues(self, actor: Actor, who_decide: Mapping[UUID, str]) -> list[Colleague]:
        """Whom a task can be given to, and how many each is on."""
        self._policy.read_exceptions(actor)
        row = CustodyExceptionRow
        statement = (
            within(select(row.reviewer_id, func.count()), row, EVERYWHERE)
            .where(row.status == ExceptionStatus.IN_REVIEW.value, row.reviewer_id.in_(who_decide))
            .group_by(row.reviewer_id)
        )
        on = {person_id: tasks for person_id, tasks in self._session.execute(statement)}
        found = [Colleague(one, name, on.get(one, 0)) for one, name in who_decide.items()]
        return sorted(found, key=lambda one: (one.name.casefold(), str(one.id)))

    def _cards(self, rows: Sequence[CustodyExceptionRow]) -> list[TaskCard]:
        people = {one for row in rows for one in (row.reviewer_id, row.resolved_by) if one}
        names = self._names_of(self._session, people) if people else {}
        return [
            TaskCard(
                row,
                names.get(row.reviewer_id) if row.reviewer_id else None,
                names.get(row.resolved_by) if row.resolved_by else None,
            )
            for row in rows
        ]

    def _notes(self, exception_id: UUID) -> list[NoteCard]:
        row = TaskNoteRow
        statement = within(select(row), row, EVERYWHERE).where(row.exception_id == exception_id)
        found = list(self._session.scalars(statement.order_by(row.created_at, row.id)))
        people = {one for note in found for one in (note.written_by, note.to_person) if one}
        names = self._names_of(self._session, people) if people else {}
        return [
            NoteCard(
                note.kind,
                note.text,
                names.get(note.written_by),
                names.get(note.to_person) if note.to_person else None,
                note.created_at,
            )
            for note in found
        ]

    def one(self, actor: Actor, exception_id: UUID) -> ExceptionDetail:
        self._policy.read_exceptions(actor)
        statement = select(CustodyExceptionRow).where(CustodyExceptionRow.id == exception_id)
        found = self._session.scalars(
            within(statement, CustodyExceptionRow, EVERYWHERE).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        if found is None:
            raise NotFound("Exception not found.")
        events = [*self._events(found), *self._strays(found)]
        [card] = self._cards([found])
        named = self._names.of(_holders_in(events))
        return ExceptionDetail(card, events, named, self._notes(found.id))

    def correction(self, actor: Actor, correction_id: UUID) -> CorrectionDetail:
        self._policy.read_exceptions(actor)
        row = CustodyCorrectionRow
        found: CustodyCorrectionRow | None = self._session.scalars(
            within(select(row).where(row.id == correction_id), row, EVERYWHERE).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        if found is None:
            raise NotFound("Correction not found.")
        sides = [
            Holder(found.from_kind, str(found.from_id)),  # type: ignore[arg-type]
            Holder(found.to_kind, str(found.to_id)),  # type: ignore[arg-type]
        ]
        no_phone = not self._holders.has_a_phone(sides[1])
        return CorrectionDetail(found, self._names.of(sides), no_phone)

    def our_word(self, actor: Actor, parcel_id: UUID, now: datetime) -> OurWordOnParcel:
        self._policy.read_exceptions(actor)
        may_change = may_still_change(self._session, parcel_id, now)
        found = our_word_on(self._session, parcel_id)
        if found is None:
            return OurWordOnParcel(None, may_change)
        names = self._names_of(self._session, list(found.people))
        is_correction = parcel_of_correction(self._session, found.cause_id) is not None
        word = NamedOurWord(
            correction_id=found.cause_id if is_correction else None,
            giver_kind=found.giver_kind,
            giver_id=found.giver_id,
            people=[NamedPerson(one, names.get(one)) for one in found.people],
            written_at=found.written_at,
            object_until=found.object_until,
            objected=found.objected,
            objected_at=found.objected_at,
            undone_at=found.undone_at,
            answer=found.answer,
        )
        return OurWordOnParcel(word, may_change)

    def _events(self, exception: CustodyExceptionRow) -> list[ReportedEvent]:
        event, outcome = DeviceEventRow, DeviceEventOutcomeRow
        statement = (
            select(event, outcome)
            .join(outcome, outcome.device_event_id == event.id)
            .where(event.id.in_(exception.device_event_ids))
            .order_by(event.receipt_order)
        )
        scoped = within(within(statement, event, EVERYWHERE), outcome, EVERYWHERE)
        return [
            ReportedEvent(
                sent.id,
                sent.device_id,
                sent.sequence,
                sent.kind,
                became.applied_state,
                became.reason,
                became.flags,
                sent.occurred_at,
                sent.received_at,
                _without_codes(sent.payload),
            )
            for sent, became in self._session.execute(scoped)
        ]

    def _strays(self, exception: CustodyExceptionRow) -> list[ReportedEvent]:
        statement = select(StrayEventRow).where(StrayEventRow.id == exception.stray_event_id)
        return [
            ReportedEvent(
                stray.id,
                stray.device_id,
                stray.sequence,
                None,
                "quarantined",
                stray.reason,
                (),
                None,
                stray.received_at,
                None,
            )
            for stray in self._session.scalars(within(statement, StrayEventRow, EVERYWHERE))
        ]


def _without_codes(payload: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    if payload is None:
        return None
    return {name: value for name, value in payload.items() if name not in KEPT_BACK}


@dataclass(frozen=True)
class EventResult:
    outcome: str
    reason: str | None


class SyncQueries:
    """What became of the events a device just sent. For that device only."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def results(self, device_id: UUID, sequences: Collection[int]) -> Mapping[int, EventResult]:
        event, outcome = DeviceEventRow, DeviceEventOutcomeRow
        statement = (
            select(event.sequence, outcome.applied_state, outcome.reason)
            .join(outcome, outcome.device_event_id == event.id)
            .where(event.device_id == device_id, event.sequence.in_(sequences))
        )
        scoped = within(within(statement, event, EVERYWHERE), outcome, EVERYWHERE)
        return {
            row.sequence: EventResult(row.applied_state.upper(), row.reason)
            for row in self._session.execute(scoped)
        }


def parcels_to_recheck(session: Session, window_ends: datetime, limit: int) -> list[UUID]:
    """Parcels with an event whose window is over, or that the server may have learned of since.
    Those checked longest ago come first, so none is left out for ever."""
    row = DeviceEventOutcomeRow
    statement = (
        select(row.parcel_id)
        .where(
            row.applied_state == "pending",
            or_(row.received_at <= window_ends, row.reason == UNKNOWN_PARCEL),
        )
        .group_by(row.parcel_id)
        .order_by(func.min(row.judged_at))
        .limit(limit)
    )
    found = session.scalars(within(statement, row, EVERYWHERE))
    return [parcel_id for parcel_id in found if parcel_id is not None]


def unconfirmed_since(session: Session, before: datetime, limit: int) -> list[UUID]:
    """Applied hand-offs that only the releasing side reported, and nobody was told about."""
    row, alert = DeviceEventOutcomeRow, CustodyExceptionRow
    told = within(
        select(alert.id).where(
            alert.kind == ExceptionKind.UNCONFIRMED.value,
            alert.device_event_ids == array([row.device_event_id]),
        ),
        alert,
        EVERYWHERE,
    ).exists()
    statement = (
        select(row.device_event_id)
        .where(row.awaiting_confirmation, row.applied_at <= before, ~told)
        .order_by(row.applied_at)
        .limit(limit)
    )
    return list(session.scalars(within(statement, row, EVERYWHERE)))


def open_tasks_about_people(session: Session, after: UUID | None, limit: int) -> list[UUID]:
    row = CustodyExceptionRow
    kinds = (ExceptionKind.LEFT_WITH_PARCELS.value, ExceptionKind.RIDER_SILENT.value)
    statement = select(row.id).where(row.status != "resolved", row.kind.in_(kinds))
    if after is not None:
        statement = statement.where(row.id > after)
    return list(session.scalars(within(statement.order_by(row.id).limit(limit), row, EVERYWHERE)))


def open_tasks_about_parcels(session: Session, after: UUID | None, limit: int) -> list[UUID]:
    """Those that end by themselves, in the order of their ids."""
    row = CustodyExceptionRow
    kinds = (
        ExceptionKind.CODE_LOCKED.value,
        ExceptionKind.STANDING_STILL.value,
        ExceptionKind.MESSAGE_NOT_DELIVERED.value,
        ExceptionKind.NUMBER_CHANGE_ASKED.value,
        ExceptionKind.NUMBER_CHANGE_OBJECTED.value,
    )
    statement = select(row.id).where(row.status != "resolved", row.kind.in_(kinds))
    if after is not None:
        statement = statement.where(row.id > after)
    return list(session.scalars(within(statement.order_by(row.id).limit(limit), row, EVERYWHERE)))


def is_arrival_in_doubt(session: Session, parcel_id: UUID) -> bool:
    """Somebody looks into a hand-off of this parcel that only the one who gave it away told us
    of."""
    row = CustodyExceptionRow
    task = select(row.id).where(
        row.parcel_id == parcel_id,
        row.kind == ExceptionKind.UNCONFIRMED.value,
        row.status != ExceptionStatus.RESOLVED.value,
        row.detail.is_distinct_from(SELLER_DID_NOT_ASK),
    )
    return session.scalar(within(task, row, EVERYWHERE).limit(1)) is not None


def parcel_of_exception(session: Session, exception_id: UUID) -> UUID | None:
    row = CustodyExceptionRow
    found: UUID | None = session.scalar(
        within(select(row.parcel_id).where(row.id == exception_id), row, EVERYWHERE)
    )
    return found


def parcel_of_correction(session: Session, correction_id: UUID) -> UUID | None:
    row = CustodyCorrectionRow
    found: UUID | None = session.scalar(
        within(select(row.parcel_id).where(row.id == correction_id), row, EVERYWHERE)
    )
    return found


NumberEnds = Callable[[Session, Collection[UUID]], Mapping[UUID, str]]


@dataclass(frozen=True)
class PutDown:
    """What our staff wrote down about whoever reads it. Not who wrote it, nor why."""

    id: UUID
    parcel_id: UUID
    parcel_ends_in: str
    to_kind: str
    to_id: UUID
    happened_at: datetime
    applied_at: datetime
    objection: ExceptionStatus | None
    answer: Answer | None


@dataclass(frozen=True)
class PutDowns:
    items: Sequence[PutDown]
    next_cursor: str | None


def put_down_to(
    session: Session, holders: Collection[Holder], ends_of: NumberEnds, request: PageRequest
) -> PutDowns:
    row, task = CustodyCorrectionRow, CustodyExceptionRow
    theirs = or_(*(and_(row.to_kind == one.kind, row.to_id == UUID(one.id)) for one in holders))
    statement = within(select(row).where(row.applied_at.is_not(None)), row, theirs)
    page = fetch_page(session, statement, request, created_at=row.created_at, row_id=row.id)
    objected = and_(
        task.kind == ExceptionKind.UNCONFIRMED.value,
        task.device_event_ids[1].in_([one.id for one in page.items]),
    )
    said = {
        ids[0]: (ExceptionStatus(status), Answer(answer) if answer else None)
        for ids, status, answer in session.execute(
            within(select(task.device_event_ids, task.status, task.answer), task, objected)
        )
    }
    ends = ends_of(session, [one.parcel_id for one in page.items])
    items = [
        PutDown(
            one.id,
            one.parcel_id,
            ends[one.parcel_id],
            one.to_kind,
            one.to_id,
            one.happened_at,
            one.applied_at,
            *said.get(one.id, (None, None)),
        )
        for one in page.items
        if one.applied_at is not None
    ]
    return PutDowns(items, page.next_cursor)


DENIALS = (HOLDER_OBJECTS, RECIPIENT_OBJECTS)


def objection_is_open(session: Session, parcel_id: UUID) -> bool:
    """Whether somebody says that they never had this parcel, and nobody has decided. Until then
    no one is charged for it."""
    row = CustodyExceptionRow
    statement = select(row.id).where(
        row.parcel_id == parcel_id,
        row.kind == ExceptionKind.UNCONFIRMED.value,
        row.detail.in_(DENIALS),
        row.status != ExceptionStatus.RESOLVED.value,
    )
    return session.scalar(within(statement.limit(1), row, EVERYWHERE)) is not None


def may_still_change(session: Session, parcel_id: UUID, now: datetime) -> bool:
    """Whoever ends a claim or counts money as settled asks this. It is true while somebody
    denies what our staff wrote, while the recipient still can, and while nobody has reached them
    after the message about it did not arrive."""
    word = our_word_on(session, parcel_id)
    if objection_is_open(session, parcel_id) or (word is not None and word.is_open(now)):
        return True
    if word is None or word.undone_at is not None:
        return False
    row = CustodyExceptionRow
    unheard = select(row.id).where(
        row.parcel_id == parcel_id,
        row.kind == ExceptionKind.MESSAGE_NOT_DELIVERED.value,
        row.status != ExceptionStatus.RESOLVED.value,
        row.created_at >= word.written_at,
    )
    return session.scalar(within(unheard.limit(1), row, EVERYWHERE)) is not None


def nobody_answers_for(session: Session, parcel_id: UUID) -> bool:
    """Somebody looked into a denial and nobody knows where the parcel is. It is looked for, and
    our word alone charges nobody."""
    row = CustodyExceptionRow
    newest = (
        select(row.answer)
        .where(row.parcel_id == parcel_id, row.detail.in_(DENIALS), row.resolved_at.is_not(None))
        .order_by(row.resolved_at.desc())
        .limit(1)
    )
    answer: str | None = session.scalar(within(newest, row, EVERYWHERE))
    return answer == Answer.NOT_FOUND.value


@dataclass(frozen=True)
class OurWordOn:
    """A delivery that stands on our word, for its recipient and for whoever writes to them."""

    id: UUID
    cause_id: UUID
    giver_kind: str
    giver_id: UUID
    people: Collection[UUID]
    written_at: datetime
    object_until: datetime
    objected: Said | None
    objected_at: datetime | None
    undone_at: datetime | None
    answer: Answer | None

    def is_open(self, now: datetime) -> bool:
        return self.undone_at is None and self.objected_at is None and now < self.object_until


def our_word_on(session: Session, parcel_id: UUID) -> OurWordOn | None:
    row, task = DeliveredByOurWordRow, CustodyExceptionRow
    newest = (
        select(row).where(row.parcel_id == parcel_id).order_by(row.written_at.desc(), row.id.desc())
    )
    word = session.scalars(within(newest.limit(1), row, EVERYWHERE)).one_or_none()
    if word is None:
        return None
    theirs = select(task.answer).where(
        task.detail == RECIPIENT_OBJECTS, task.device_event_ids == [word.id]
    )
    answer = session.scalar(within(theirs, task, EVERYWHERE))
    return OurWordOn(
        word.id,
        word.cause_id,
        word.giver_kind,
        word.giver_id,
        word.people,
        word.written_at,
        word.object_until,
        Said(word.objected) if word.objected else None,
        word.objected_at,
        word.undone_at,
        Answer(answer) if answer else None,
    )
