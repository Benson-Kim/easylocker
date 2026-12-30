from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import and_, any_, func, or_, select, true
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.orm import Session, aliased

from app.features.custody.domain.exception import (
    AFTER_THE_HOLD,
    CODE_WAS_RIGHT,
    HOLDER_OBJECTS,
    ExceptionKind,
    ExceptionStatus,
    Ruling,
)
from app.features.custody.domain.outcome import UNKNOWN_PARCEL, AppliedState, Became, WhyNotDone
from app.features.custody.domain.positions import KeptPosition, was_signed, without_position
from app.features.custody.policy import CustodyPolicy
from app.features.custody.ports import HolderNames, KnownHolders, NamedHolder
from app.features.custody.tables import (
    CustodyCorrectionRow,
    CustodyEventRow,
    CustodyExceptionRow,
    DeviceEventOutcomeRow,
    DeviceEventRow,
    EventPositionRow,
    StrayEventRow,
    to_position,
)
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.tenancy import within
from easylocker_rules import Holder
from easylocker_rules.errors import InvalidRuleInputError

EVERYWHERE = Scope.all_organisations()
KEPT_BACK = frozenset({"paper_code"})
"""A code printed on paper still works until its parcel is keyed in."""


class ExceptionOrder(str, Enum):
    NEWEST = "newest"
    OLDEST = "oldest"


@dataclass(frozen=True)
class ExceptionFilter:
    status: ExceptionStatus | None = None
    kind: ExceptionKind | None = None
    device_id: UUID | None = None
    parcel_id: UUID | None = None
    order: ExceptionOrder = ExceptionOrder.NEWEST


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
    position_is_gone: bool = False


@dataclass(frozen=True)
class ExceptionDetail:
    exception: CustodyExceptionRow
    events: Sequence[ReportedEvent]
    holders: Sequence[NamedHolder]

    def __getattr__(self, name: str) -> Any:
        return getattr(self.exception, name)


@dataclass(frozen=True)
class CorrectionDetail:
    correction: CustodyCorrectionRow
    holders: Sequence[NamedHolder]
    taker_has_no_device: bool

    def __getattr__(self, name: str) -> Any:
        return getattr(self.correction, name)


@dataclass(frozen=True)
class ReceiptDetail:
    receipt: "Receipt"
    given_by: str | None

    def __getattr__(self, name: str) -> Any:
        return getattr(self.receipt, name)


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


class ExceptionQueries:
    def __init__(
        self, session: Session, policy: CustodyPolicy, names: HolderNames, holders: KnownHolders
    ) -> None:
        self._session = session
        self._policy = policy
        self._names = names
        self._holders = holders

    def page(
        self, actor: Actor, wanted: ExceptionFilter, request: PageRequest
    ) -> Page[CustodyExceptionRow]:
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
        return fetch_page(
            self._session,
            statement,
            request,
            created_at=row.created_at,
            row_id=row.id,
            oldest_first=wanted.order is ExceptionOrder.OLDEST,
        )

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
        return ExceptionDetail(found, events, self._names.of(_holders_in(events)))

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

    def receipt(self, actor: Actor, parcel_id: UUID) -> ReceiptDetail:
        self._policy.read_exceptions(actor)
        found = receipt_of(self._session, parcel_id)
        if found is None:
            raise NotFound("This parcel was not given out.", code="not_given_out")
        [giver] = self._names.of([Holder(found.from_kind, str(found.from_id))])  # type: ignore[arg-type]
        return ReceiptDetail(found, giver.name)

    def _events(self, exception: CustodyExceptionRow) -> list[ReportedEvent]:
        event, outcome = DeviceEventRow, DeviceEventOutcomeRow
        statement = (
            select(event, outcome)
            .join(outcome, outcome.device_event_id == event.id)
            .where(event.id.in_(exception.device_event_ids))
            .order_by(event.receipt_order)
        )
        scoped = within(within(statement, event, EVERYWHERE), outcome, EVERYWHERE)
        rows = self._session.execute(scoped).all()
        kept = _positions_of(self._session, [sent.id for sent, _ in rows])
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
                _facts(sent.payload, kept.get(sent.id)),
                sent.payload is not None and was_signed(sent.payload) and sent.id not in kept,
            )
            for sent, became in rows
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


def _positions_of(session: Session, events: Collection[UUID]) -> dict[UUID, KeptPosition]:
    """What is still kept of where the devices were."""
    row = EventPositionRow
    statement = within(select(row).where(row.device_event_id.in_(events)), row, EVERYWHERE)
    return {item.device_event_id: to_position(item) for item in session.scalars(statement)}


def _facts(
    payload: Mapping[str, Any] | None, position: KeptPosition | None
) -> Mapping[str, Any] | None:
    if payload is None:
        return None
    said = without_position(payload)
    shown = {name: value for name, value in said.items() if name not in KEPT_BACK}
    return {**shown, "position": position.signed} if position else shown


@dataclass(frozen=True)
class EventResult:
    outcome: Became
    reason: WhyNotDone | None


@dataclass(frozen=True)
class AskedAgain:
    """What changed from `since` on, among the events numbered above `after`."""

    since: datetime
    after: int
    limit: int


@dataclass(frozen=True)
class LaterResult:
    """with_device is None as long as nothing moved the parcel, or when it is about no parcel.
    left_while_stopped until a person settled it."""

    sequence: int
    outcome: Became
    reason: WhyNotDone | None
    awaits_other_side: bool
    corrected_at: datetime | None
    with_device: bool | None
    left_while_stopped: bool


class SyncQueries:
    """What became of the events a device just sent. For that device only."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def changed(self, device_id: UUID, holder: Holder, asked: AskedAgain) -> Sequence[LaterResult]:
        """In the order of the log. A parcel that moved since is told as well, because its holder
        may not have recorded that it left them."""
        event, outcome, link = DeviceEventRow, DeviceEventOutcomeRow, CustodyEventRow
        decision = CustodyExceptionRow
        own, judged_at = aliased(link), func.coalesce(outcome.judged_at, outcome.received_at)
        own_order = within(
            select(own.chain_order).where(own.device_event_id == event.id).correlate(event),
            own,
            EVERYWHERE,
        ).scalar_subquery()
        corrected_at = within(
            select(func.max(link.created_at)).where(
                link.parcel_id == outcome.parcel_id,
                link.kind == "CORRECTIVE",
                or_(link.from_kind != link.to_kind, link.from_id != link.to_id),
                or_(
                    link.chain_order > own_order,
                    and_(own_order.is_(None), link.created_at > judged_at),
                ),
                outcome.applied_state != AppliedState.RESOLVED.value,
            ),
            link,
            EVERYWHERE,
        ).scalar_subquery()
        with_device = within(
            select(and_(link.to_kind == holder.kind, link.to_id == UUID(holder.id)))
            .where(link.parcel_id == outcome.parcel_id)
            .order_by(link.chain_order.desc())
            .limit(1),
            link,
            EVERYWHERE,
        ).scalar_subquery()
        has_moved = within(
            select(link.id).where(
                link.parcel_id == outcome.parcel_id, link.created_at >= asked.since
            ),
            link,
            EVERYWHERE,
        ).exists()
        decided = within(
            select(func.unnest(decision.device_event_ids)).where(
                decision.device_id == device_id, decision.resolved_at >= asked.since
            ),
            decision,
            EVERYWHERE,
        )
        left_while_stopped = within(
            select(decision.id).where(
                decision.device_id == device_id,
                decision.kind == ExceptionKind.RELEASED_ON_HOLD.value,
                decision.detail == AFTER_THE_HOLD,
                decision.status != ExceptionStatus.RESOLVED.value,
                event.id == any_(decision.device_event_ids),
            ),
            decision,
            EVERYWHERE,
        ).exists()
        statement = (
            select(
                event.sequence,
                outcome.applied_state,
                outcome.reason,
                outcome.awaiting_confirmation,
                corrected_at.label("corrected_at"),
                with_device.label("with_device"),
                left_while_stopped.label("left_while_stopped"),
            )
            .join(outcome, outcome.device_event_id == event.id)
            .where(
                event.device_id == device_id,
                event.sequence > asked.after,
                or_(
                    judged_at >= asked.since,
                    outcome.confirmed_at >= asked.since,
                    has_moved,
                    event.id.in_(decided),
                ),
            )
            .order_by(event.sequence)
            .limit(asked.limit)
        )
        scoped = within(within(statement, event, EVERYWHERE), outcome, EVERYWHERE)
        return [
            LaterResult(
                row.sequence,
                AppliedState(row.applied_state).told,
                row.reason,
                row.awaiting_confirmation,
                row.corrected_at,
                row.with_device,
                row.left_while_stopped,
            )
            for row in self._session.execute(scoped)
        ]

    def results(self, device_id: UUID, sequences: Collection[int]) -> Mapping[int, EventResult]:
        event, outcome = DeviceEventRow, DeviceEventOutcomeRow
        statement = (
            select(event.sequence, outcome.applied_state, outcome.reason)
            .join(outcome, outcome.device_event_id == event.id)
            .where(event.device_id == device_id, event.sequence.in_(sequences))
        )
        scoped = within(within(statement, event, EVERYWHERE), outcome, EVERYWHERE)
        return {
            row.sequence: EventResult(AppliedState(row.applied_state).told, row.reason)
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
        ExceptionKind.NOT_FOUND_AT_SHOP.value,
        ExceptionKind.REFUSAL_IN_DOUBT.value,
    )
    statement = select(row.id).where(row.status != "resolved", row.kind.in_(kinds))
    if after is not None:
        statement = statement.where(row.id > after)
    return list(session.scalars(within(statement.order_by(row.id).limit(limit), row, EVERYWHERE)))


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


@dataclass(frozen=True)
class PutDown:
    """What our staff wrote down about whoever reads it. Not who wrote it, nor why."""

    id: UUID
    parcel_id: UUID
    to_kind: str
    to_id: UUID
    happened_at: datetime
    applied_at: datetime
    objection: ExceptionStatus | None


@dataclass(frozen=True)
class PutDowns:
    items: Sequence[PutDown]
    next_cursor: str | None


def put_down_to(session: Session, holders: Collection[Holder], request: PageRequest) -> PutDowns:
    row, task = CustodyCorrectionRow, CustodyExceptionRow
    theirs = or_(*(and_(row.to_kind == one.kind, row.to_id == UUID(one.id)) for one in holders))
    statement = within(select(row).where(row.applied_at.is_not(None)), row, theirs)
    page = fetch_page(session, statement, request, created_at=row.created_at, row_id=row.id)
    objected = and_(
        task.kind == ExceptionKind.UNCONFIRMED.value,
        task.device_event_ids[1].in_([one.id for one in page.items]),
    )
    said = {
        ids[0]: ExceptionStatus(status)
        for ids, status in session.execute(
            within(select(task.device_event_ids, task.status), task, objected)
        )
    }
    items = [
        PutDown(
            one.id,
            one.parcel_id,
            one.to_kind,
            one.to_id,
            one.happened_at,
            one.applied_at,
            said.get(one.id),
        )
        for one in page.items
        if one.applied_at is not None
    ]
    return PutDowns(items, page.next_cursor)


def objection_is_open(session: Session, parcel_id: UUID) -> bool:
    """Whether somebody says that they never had this parcel, and nobody has decided. Until then
    no one is charged for it."""
    row = CustodyExceptionRow
    statement = select(row.id).where(
        row.parcel_id == parcel_id,
        row.kind == ExceptionKind.UNCONFIRMED.value,
        row.detail == HOLDER_OBJECTS,
        row.status != ExceptionStatus.RESOLVED.value,
    )
    return session.scalar(within(statement.limit(1), row, EVERYWHERE)) is not None


def recorded_after_the_end(
    session: Session, after: UUID | None = None, limit: int = 1, parcel_id: UUID | None = None
) -> Sequence[tuple[UUID, datetime]]:
    """Parcels that a device recorded after they had ended, each with the newest time, until a
    person settled it. In the order of their ids."""
    row = CustodyExceptionRow
    statement = select(row.parcel_id, func.max(row.created_at)).where(
        row.kind == ExceptionKind.AFTER_TERMINAL.value,
        row.status != ExceptionStatus.RESOLVED.value,
        row.parcel_id.is_not(None),
        row.parcel_id > after if after else true(),
        row.parcel_id == parcel_id if parcel_id else true(),
    )
    paged = statement.group_by(row.parcel_id).order_by(row.parcel_id).limit(limit)
    return [(one, at) for one, at in session.execute(within(paged, row, EVERYWHERE)).all()]


class GivenOutHow(str, Enum):
    """CODE: the right code was checked, also when the parcel was not on record there and support
    accepted it later. OLD_CODE: a shop without network took one that had been replaced. TWO_PEOPLE:
    support accepted it without a right code. WRITTEN_LATER: no device recorded it, and two people
    wrote it down."""

    CODE = "code"
    OLD_CODE = "old_code"
    TWO_PEOPLE = "two_people"
    WRITTEN_LATER = "written_later"


@dataclass(frozen=True)
class Receipt:
    """How a parcel left us for good. It says that it was handed over, and nothing about the state
    of the goods. clock_in_doubt: the device had a wrong clock, so the time is ours."""

    parcel_id: UUID
    to_kind: str
    from_kind: str
    from_id: UUID
    at: datetime
    recorded_at: datetime
    how: GivenOutHow
    clock_in_doubt: bool
    correction_id: UUID | None
    taken_by: str | None
    """Who collected it, when the staff said so. None: nobody was asked, which is no answer."""
    id_seen: bool | None
    """None: nobody was asked whether they showed an ID. That is not a no."""


def receipt_of(session: Session, parcel_id: UUID) -> Receipt | None:
    """None while we have it, also after goods that were put back."""
    row, outcome = CustodyEventRow, DeviceEventOutcomeRow
    moved = or_(row.from_kind != row.to_kind, row.from_id != row.to_id)
    newest = (
        select(row, outcome.flags)
        .outerjoin(outcome, outcome.device_event_id == row.device_event_id)
        .where(row.parcel_id == parcel_id, moved)
        .order_by(row.chain_order.desc())
        .limit(1)
    )
    scoped = within(within(newest, row, EVERYWHERE), outcome, EVERYWHERE)
    found = session.execute(scoped).one_or_none()
    if found is None or found[0].to_kind not in ("RECIPIENT", "SELLER"):
        return None
    link, flags = found[0], found[1] or ()
    return Receipt(
        parcel_id,
        link.to_kind,
        link.from_kind,
        link.from_id,
        link.occurred_at,
        link.created_at,
        _how_given_out(session, link, flags),
        "CLOCK_SUSPECT" in flags,
        link.correction_id,
        link.taken_by,
        link.id_seen,
    )


def _how_given_out(session: Session, link: CustodyEventRow, flags: Sequence[str]) -> GivenOutHow:
    if link.correction_id is not None:
        return GivenOutHow.WRITTEN_LATER
    if link.device_event_id is not None:
        return GivenOutHow.OLD_CODE if "KNOWN_RISK" in flags else GivenOutHow.CODE
    task = CustodyExceptionRow
    accepted = and_(task.device_event_ids == link.corrects, task.ruling == Ruling.ACCEPTED.value)
    kinds = session.scalars(within(select(task.kind), task, accepted)).all()
    right = {kind.value for kind in CODE_WAS_RIGHT}
    return GivenOutHow.CODE if kinds and right.issuperset(kinds) else GivenOutHow.TWO_PEOPLE


def searches_open(session: Session, parcel_ids: Collection[UUID]) -> Mapping[UUID, UUID]:
    """For each of these parcels that its shop cannot find, the task about it."""
    row = CustodyExceptionRow
    statement = select(row.parcel_id, row.id).where(
        row.parcel_id.in_(parcel_ids),
        row.status != "resolved",
        row.kind == ExceptionKind.NOT_FOUND_AT_SHOP.value,
    )
    found = session.execute(within(statement, row, EVERYWHERE))
    return {parcel_id: exception_id for parcel_id, exception_id in found if parcel_id is not None}


def last_moves(session: Session, parcel_ids: Collection[UUID]) -> Mapping[UUID, UUID]:
    """The newest entry of the chain of each parcel that has one."""
    row = CustodyEventRow
    statement = (
        select(row.parcel_id, row.id)
        .where(row.parcel_id.in_(parcel_ids))
        .distinct(row.parcel_id)
        .order_by(row.parcel_id, row.chain_order.desc())
    )
    found = session.execute(within(statement, row, EVERYWHERE))
    return {parcel_id: move_id for parcel_id, move_id in found}


def was_at(session: Session, parcel_id: UUID, location_id: UUID) -> bool:
    row = CustodyEventRow
    at = select(row.id).where(
        row.parcel_id == parcel_id,
        or_(
            and_(row.from_kind == "LOCATION", row.from_id == location_id),
            and_(row.to_kind == "LOCATION", row.to_id == location_id),
        ),
    )
    return session.scalars(within(at.limit(1), row, EVERYWHERE)).first() is not None


def is_arrival_in_doubt(session: Session, parcel_id: UUID) -> bool:
    """Somebody looks into a hand-off of this parcel that only the one who gave it away told us
    of."""
    row = CustodyExceptionRow
    task = select(row.id).where(
        row.parcel_id == parcel_id,
        row.kind == ExceptionKind.UNCONFIRMED.value,
        row.status != ExceptionStatus.RESOLVED.value,
    )
    return session.scalar(within(task, row, EVERYWHERE).limit(1)) is not None
