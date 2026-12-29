from collections.abc import Collection, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, TypeVar
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, and_, any_, func, literal, not_, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from sqlalchemy.sql import Delete, Select, Update

from app.features.custody.domain.chain import AccessRecord, ChainLink
from app.features.custody.domain.correction import Correction
from app.features.custody.domain.exception import (
    CustodyException,
    ExceptionKind,
    ExceptionStatus,
)
from app.features.custody.domain.log import ClosedGap, Entry, Held, StoredEvent, StrayEntry
from app.features.custody.domain.note import TaskNote
from app.features.custody.domain.our_word import DeliveredByOurWord
from app.features.custody.domain.outcome import EventOutcome
from app.features.custody.ports import CustodyRules
from app.features.custody.tables import (
    AccessLogRow,
    CustodyCorrectionRow,
    CustodyEventRow,
    CustodyExceptionRow,
    DeliveredByOurWordRow,
    DeviceEventOutcomeRow,
    DeviceEventRow,
    DeviceGapRow,
    StrayEventRow,
    TaskNoteRow,
    to_correction,
    to_exception,
    to_our_word,
    to_outcome,
    to_stored,
)
from app.features.settings.queries import (
    CUSTODY_CLOCK_SKEW_MINUTES,
    CUSTODY_DECIDE_WITHIN_HOURS,
    CUSTODY_GAP_ALERT_HOURS,
    CUSTODY_PAPER_MAX_AGE_DAYS,
    CUSTODY_PENDING_WINDOW_HOURS,
    CUSTODY_UNCONFIRMED_ALERT_HOURS,
    DEVICES_HEAR_WITHIN_HOURS,
    GRANTS_LOCKED_ANSWER_MINUTES,
    RIDERS_CALL_WITHIN_MINUTES,
    SqlSettingValues,
)
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.versioning import update_versioned
from easylocker_rules import AppliedHandover, CustodySettings, Holder

EVERYWHERE = Scope.all_organisations()
DISPUTE_WINDOW = timedelta(minutes=30)
WAITING_AT_ONCE = 200
ACCEPTED = ("applied", "duplicate")
Statement = TypeVar("Statement", Select[Any], Update, Delete)


def _all(statement: Statement, *tables: Any) -> Statement:
    """The applier acts for no organisation. What people read goes through the queries."""
    for table in tables:
        statement = within(statement, table, EVERYWHERE)
    return statement


class SqlEventLog:
    def __init__(self, session: Session) -> None:
        self._session = session

    def held(self, device_id: UUID, acknowledged_through: int, entries: Sequence[Entry]) -> Held:
        named = {number for entry in entries if (number := entry.own_number(device_id))}
        nearby = {*named, *(number - 1 for number in named)}
        row = DeviceEventRow
        found = self._session.execute(
            _all(
                select(row.sequence, row.event_hash, row.kind).where(
                    row.device_id == device_id,
                    or_(
                        row.sequence.in_(nearby),
                        row.event_hash.in_([entry.event_hash for entry in entries]),
                    ),
                ),
                row,
            )
        ).all()
        ahead = self._session.scalars(
            _all(
                select(row.sequence).where(
                    row.device_id == device_id, row.sequence > acknowledged_through
                ),
                row,
            )
        )
        return Held(
            acknowledged_through,
            {item.sequence: item.event_hash for item in found},
            {item.sequence for item in found if item.kind is None},
            frozenset(ahead),
        )

    def add(self, events: Sequence[StoredEvent]) -> None:
        for event in events:
            read = event.entry.event
            storable = read is not None and b"\\u0000" not in event.entry.raw
            self._session.add(
                DeviceEventRow(
                    id=event.id,
                    device_id=event.device_id,
                    sequence=event.sequence,
                    kind=read.kind if read else None,
                    payload=dict(read.payload) if read and storable else None,
                    prev_hash=bytes.fromhex(read.prev_hash) if read else None,
                    signature=bytes.fromhex(read.signature) if read else None,
                    occurred_at=event.entry.occurred_at,
                    raw=event.entry.raw,
                    event_hash=event.entry.event_hash,
                    status_at_receipt=event.status_at_receipt,
                    revoked_at_sequence=event.revoked_at_sequence,
                    received_at=event.received_at,
                )
            )
            self._session.flush()
        self._session.add_all(
            DeviceEventOutcomeRow(**_outcome_values(EventOutcome(event.id, event.received_at)))
            for event in events
        )
        self._session.flush()

    def add_stray(self, stray: StrayEntry) -> bool:
        kept = self._session.scalar(
            select(StrayEventRow.id)
            .where(
                StrayEventRow.device_id == stray.device_id,
                StrayEventRow.raw_hash == stray.entry.raw_hash,
            )
            .execution_options(**_scoped(StrayEventRow))
        )
        if kept is not None:
            return False
        self._session.add(
            StrayEventRow(
                id=stray.id,
                device_id=stray.device_id,
                sequence=stray.sequence,
                raw=stray.entry.raw,
                raw_hash=stray.entry.raw_hash,
                reason=stray.reason,
                received_at=stray.received_at,
            )
        )
        self._session.flush()
        return True

    def at(self, device_id: UUID, sequence: int) -> StoredEvent | None:
        row = self._session.scalars(
            _all(
                select(DeviceEventRow).where(
                    DeviceEventRow.device_id == device_id, DeviceEventRow.sequence == sequence
                ),
                DeviceEventRow,
            )
        ).one_or_none()
        return to_stored(row) if row else None

    def first_behind(self, device_id: UUID, sequence: int) -> StoredEvent | None:
        row = self._session.scalars(
            _all(
                select(DeviceEventRow)
                .where(DeviceEventRow.device_id == device_id, DeviceEventRow.sequence > sequence)
                .order_by(DeviceEventRow.sequence)
                .limit(1),
                DeviceEventRow,
            )
        ).one_or_none()
        return to_stored(row) if row else None

    def add_gap(self, gap: ClosedGap) -> None:
        self._session.add(
            DeviceGapRow(
                id=uuid4(),
                device_id=gap.device_id,
                first_missing=gap.first_missing,
                last_missing=gap.last_missing,
                reason=gap.reason,
                decided_by=gap.decided_by,
                created_at=gap.decided_at,
            )
        )
        self._session.flush()

    def door_events(
        self, device_id: UUID, sequences: Collection[int]
    ) -> Mapping[int, tuple[str, str]]:
        statement = (
            select(DeviceEventRow.sequence, DeviceEventRow.kind, DeviceEventRow.payload)
            .join(DeviceEventOutcomeRow, DeviceEventOutcomeRow.device_event_id == DeviceEventRow.id)
            .where(
                DeviceEventRow.device_id == device_id,
                DeviceEventRow.sequence.in_(sequences),
                DeviceEventRow.kind.in_(("DOOR_OPENED", "DOOR_CLOSED")),
                DeviceEventOutcomeRow.applied_state == "applied",
            )
        )
        rows = self._session.execute(_all(statement, DeviceEventRow, DeviceEventOutcomeRow))
        return {
            row.sequence: (row.kind, row.payload["compartment_id"]) for row in rows if row.payload
        }


class SqlOutcomes:
    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, event_id: UUID) -> EventOutcome:
        statement = select(DeviceEventOutcomeRow).where(
            DeviceEventOutcomeRow.device_event_id == event_id
        )
        row = self._session.scalars(
            _all(statement, DeviceEventOutcomeRow).execution_options(populate_existing=True)
        ).one()
        return to_outcome(row)

    def event(self, event_id: UUID) -> StoredEvent:
        statement = select(DeviceEventRow).where(DeviceEventRow.id == event_id)
        return to_stored(self._session.scalars(_all(statement, DeviceEventRow)).one())

    def save(self, outcome: EventOutcome) -> None:
        values = _outcome_values(outcome)
        statement = (
            update(DeviceEventOutcomeRow)
            .where(DeviceEventOutcomeRow.device_event_id == values.pop("device_event_id"))
            .values(**values)
        )
        self._session.execute(
            _all(statement, DeviceEventOutcomeRow).execution_options(synchronize_session=False)
        )

    def lock_parcel(self, parcel_id: UUID) -> None:
        name = func.hashtextextended(f"custody-parcel/{parcel_id}", 0)
        self._session.execute(select(func.pg_advisory_xact_lock(name)))

    def waiting(self, parcel_id: UUID) -> Sequence[tuple[StoredEvent, EventOutcome]]:
        return self._in_order(parcel_id, DeviceEventOutcomeRow.applied_state == "pending")

    def waited_in_vain(self, parcel_id: UUID) -> Sequence[tuple[StoredEvent, EventOutcome]]:
        row = DeviceEventOutcomeRow
        return self._in_order(
            parcel_id, and_(row.applied_state == "conflict", row.reason == "NOT_HOLDER")
        )

    def _in_order(
        self, parcel_id: UUID, which: ColumnElement[bool]
    ) -> Sequence[tuple[StoredEvent, EventOutcome]]:
        statement = (
            select(DeviceEventRow, DeviceEventOutcomeRow)
            .join(DeviceEventOutcomeRow, DeviceEventOutcomeRow.device_event_id == DeviceEventRow.id)
            .where(
                DeviceEventOutcomeRow.parcel_id == parcel_id,
                which,
            )
            .order_by(DeviceEventRow.receipt_order)
            .limit(WAITING_AT_ONCE)
            .execution_options(populate_existing=True)
        )
        rows = self._session.execute(_all(statement, DeviceEventRow, DeviceEventOutcomeRow))
        return [(to_stored(event), to_outcome(outcome)) for event, outcome in rows]

    def applied_handover(self, handover_id: UUID, parcel_id: UUID) -> AppliedHandover | None:
        found = self._newest(handover_id, parcel_id)
        if found is None:
            return None
        link, outcome, device_id = found
        return AppliedHandover(
            kind=link.kind,  # type: ignore[arg-type]
            handover_id=str(link.handover_id),
            parcel_id=str(link.parcel_id),
            device_id=str(device_id),
            reported_by=outcome.reported_by,  # type: ignore[arg-type]
            from_holder=Holder(link.from_kind, str(link.from_id)),  # type: ignore[arg-type]
            to_holder=Holder(link.to_kind, str(link.to_id)),  # type: ignore[arg-type]
        )

    def applied_event(self, handover_id: UUID, parcel_id: UUID) -> EventOutcome | None:
        found = self._newest(handover_id, parcel_id)
        return to_outcome(found[1]) if found else None

    def _newest(
        self, handover_id: UUID, parcel_id: UUID
    ) -> tuple[CustodyEventRow, DeviceEventOutcomeRow, UUID] | None:
        link, outcome, event = CustodyEventRow, DeviceEventOutcomeRow, DeviceEventRow
        statement = (
            select(link, outcome, event.device_id)
            .join(outcome, outcome.device_event_id == link.device_event_id)
            .join(event, event.id == link.device_event_id)
            .where(link.handover_id == handover_id, link.parcel_id == parcel_id)
            .order_by(link.chain_order.desc())
            .limit(1)
            .execution_options(populate_existing=True)
        )
        row = self._session.execute(_all(statement, link, outcome, event)).one_or_none()
        return (row[0], row[1], row[2]) if row else None


def _outcome_values(outcome: EventOutcome) -> dict[str, Any]:
    return {
        "device_event_id": outcome.event_id,
        "applied_state": outcome.state.value,
        "reason": outcome.reason,
        "flags": list(outcome.flags),
        "own_flags": list(outcome.own_flags),
        "movement": outcome.movement,
        "reported_by": outcome.reported_by,
        "parcel_id": outcome.parcel_id,
        "handover_id": outcome.handover_id,
        "previous_effective_at": outcome.previous_effective_at,
        "effective_at": outcome.effective_at,
        "received_at": outcome.received_at,
        "judged_at": outcome.judged_at,
        "applied_at": outcome.applied_at,
        "awaiting_confirmation": outcome.awaiting_confirmation,
        "confirmed_at": outcome.confirmed_at,
    }


class SqlChain:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, link: ChainLink) -> None:
        self._session.add(
            CustodyEventRow(
                id=link.id,
                device_event_id=link.device_event_id,
                parcel_id=link.parcel_id,
                leg_id=link.leg_id,
                kind=link.kind,
                from_kind=link.from_holder.kind,
                from_id=UUID(link.from_holder.id),
                to_kind=link.to_holder.kind,
                to_id=UUID(link.to_holder.id),
                handover_id=link.handover_id,
                grant_id=link.grant_id,
                occurred_at=link.occurred_at,
                stated_at=link.stated_at,
                lat_e7=link.position.lat_e7 if link.position else None,
                lon_e7=link.position.lon_e7 if link.position else None,
                accuracy_m=link.position.accuracy_m if link.position else None,
                distance_m=link.distance_m,
                manual=link.kind == "MANUAL",
                corrects=list(link.corrects),
                resolver_user_id=link.resolver_id,
                correction_id=link.correction_id,
                created_at=link.recorded_at,
            )
        )
        self._session.flush()

    def moved_since(self, parcel_id: UUID, moment: datetime) -> bool:
        row = CustodyEventRow
        statement = _handoffs(select(row.id), parcel_id).where(row.created_at > moment).limit(1)
        return self._session.scalar(_all(statement, row)) is not None

    def last_certain(self, parcel_id: UUID, *, but_the_last: bool) -> datetime | None:
        row, outcome = CustodyEventRow, DeviceEventOutcomeRow
        doubtful = or_(
            outcome.awaiting_confirmation, literal("CLOCK_SUSPECT") == any_(outcome.flags)
        )
        certain = func.coalesce(not_(doubtful), true()).label("certain")
        statement = (
            _handoffs(select(row.occurred_at, certain), parcel_id)
            .outerjoin(outcome, outcome.device_event_id == row.device_event_id)
            .order_by(row.chain_order.desc())
        )
        found = self._session.execute(_all(_all(statement, row), outcome)).all()
        return next((at for at, sure in found[1 if but_the_last else 0 :] if sure), None)

    def log_access(self, record: AccessRecord) -> None:
        self._session.add(
            AccessLogRow(
                id=uuid4(),
                location_id=record.location_id,
                compartment_id=record.compartment_id,
                parcel_id=record.parcel_id,
                actor_kind=record.actor_kind,
                actor_id=record.actor_id,
                action=record.action,
                outcome=record.outcome,
                device_event_id=record.device_event_id,
                occurred_at=record.occurred_at,
                reason=record.reason,
            )
        )


class SqlTaskNotes:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, note: TaskNote) -> None:
        self._session.add(
            TaskNoteRow(
                id=note.id,
                exception_id=note.exception_id,
                kind=note.kind.value,
                text=note.text,
                written_by=note.written_by,
                to_person=note.to_person,
                created_at=note.created_at,
            )
        )
        self._session.flush()


class SqlExceptions:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, exception: CustodyException) -> bool:
        """The database refuses a second alert about the same gap or hand-off."""
        added = self._session.execute(
            insert(CustodyExceptionRow.__table__)  # type: ignore[arg-type]
            .values(
                id=exception.id,
                version=exception.version,
                created_at=exception.created_at,
                kind=exception.kind.value,
                parcel_id=exception.parcel_id,
                device_id=exception.device_id,
                device_event_ids=list(exception.device_event_ids),
                stray_event_id=exception.stray_event_id,
                first_missing=exception.first_missing,
                last_missing=exception.last_missing,
                detail=exception.detail,
                due_at=exception.due_at,
                person_id=exception.person_id,
                **_exception_values(exception),
            )
            .on_conflict_do_nothing()
            .returning(CustodyExceptionRow.__table__.c.id)
            .execution_options(**_scoped(CustodyExceptionRow))
        )
        return added.first() is not None

    def lock(self, exception_id: UUID) -> CustodyException | None:
        return self._locked(CustodyExceptionRow.id == exception_id)

    def lock_open(self, event_id: UUID) -> CustodyException | None:
        return self._locked(
            CustodyExceptionRow.device_event_ids == [event_id],
            CustodyExceptionRow.status != "resolved",
            CustodyExceptionRow.kind.in_(("unconfirmed", "not_holder")),
        )

    def raised_since(self, parcel_id: UUID, kind: ExceptionKind, moment: datetime) -> bool:
        row = CustodyExceptionRow
        found = select(row.id).where(
            row.parcel_id == parcel_id, row.kind == kind.value, row.created_at > moment
        )
        return self._session.scalar(_all(found, row).limit(1)) is not None

    def raised_about(self, person_id: UUID, kind: ExceptionKind, moment: datetime) -> bool:
        row = CustodyExceptionRow
        found = select(row.id).where(
            row.person_id == person_id, row.kind == kind.value, row.created_at > moment
        )
        return self._session.scalar(_all(found, row).limit(1)) is not None

    def open_about_device(self, device_id: UUID, kind: ExceptionKind) -> CustodyException | None:
        row = CustodyExceptionRow
        return self._locked(
            row.device_id == device_id, row.kind == kind.value, row.status != "resolved"
        )

    def lock_reviewed_by(self, person_id: UUID) -> Sequence[CustodyException]:
        row = CustodyExceptionRow
        taken_up = select(row).where(
            row.reviewer_id == person_id, row.status == ExceptionStatus.IN_REVIEW.value
        )
        rows = self._session.scalars(
            _all(taken_up, row)
            .order_by(row.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return [to_exception(found) for found in rows]

    def lock_gap(self, device_id: UUID, first_missing: int) -> CustodyException | None:
        return self._locked(
            CustodyExceptionRow.device_id == device_id,
            CustodyExceptionRow.kind == "sequence_gap",
            CustodyExceptionRow.first_missing == first_missing,
        )

    def _locked(self, *conditions: Any) -> CustodyException | None:
        statement = _all(select(CustodyExceptionRow).where(*conditions), CustodyExceptionRow)
        row = self._session.scalars(
            statement.with_for_update().execution_options(populate_existing=True)
        ).one_or_none()
        return to_exception(row) if row else None

    def save(self, exception: CustodyException, expected_version: int) -> None:
        update_versioned(
            self._session,
            CustodyExceptionRow,
            exception.id,
            reach=EVERYWHERE,
            expected_version=expected_version,
            new_version=exception.version,
            values=_exception_values(exception),
        )


def _handoffs(statement: Select[Any], parcel_id: UUID) -> Select[Any]:
    """Without the entries that only settle an event and leave the parcel where it is."""
    row = CustodyEventRow
    moved = or_(row.from_kind != row.to_kind, row.from_id != row.to_id)
    return statement.where(row.parcel_id == parcel_id, moved)


class SqlCorrections:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, correction: Correction) -> None:
        self._session.add(
            CustodyCorrectionRow(
                id=correction.id,
                version=correction.version,
                parcel_id=correction.parcel_id,
                from_kind=correction.from_holder.kind,
                from_id=UUID(correction.from_holder.id),
                to_kind=correction.to_holder.kind,
                to_id=UUID(correction.to_holder.id),
                happened_at=correction.happened_at,
                evidence=correction.evidence,
                recipient_agrees=correction.recipient_agrees,
                written_by=correction.written_by,
                created_at=correction.created_at,
                updated_at=correction.updated_at,
            )
        )
        self._session.flush()

    def lock(self, correction_id: UUID) -> Correction | None:
        found = select(CustodyCorrectionRow).where(CustodyCorrectionRow.id == correction_id)
        row = self._session.scalars(
            _all(found, CustodyCorrectionRow)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        return to_correction(row) if row else None

    def last_made(self, parcel_id: UUID) -> Correction | None:
        row = CustodyCorrectionRow
        made = select(row).where(row.parcel_id == parcel_id, row.applied_at.is_not(None))
        newest = made.order_by(row.applied_at.desc(), row.id).limit(1)
        found = self._session.scalars(_all(newest, row)).one_or_none()
        return to_correction(found) if found else None

    def save(self, correction: Correction, expected_version: int) -> None:
        update_versioned(
            self._session,
            CustodyCorrectionRow,
            correction.id,
            reach=EVERYWHERE,
            expected_version=expected_version,
            new_version=correction.version,
            values={
                "applied_at": correction.applied_at,
                "applied_by": correction.applied_by,
                "updated_at": correction.updated_at,
            },
        )


class SqlWordsOfOurs:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, word: DeliveredByOurWord) -> None:
        self._session.add(
            DeliveredByOurWordRow(
                id=word.id,
                version=word.version,
                parcel_id=word.parcel_id,
                cause_id=word.cause_id,
                giver_kind=word.giver.kind,
                giver_id=UUID(word.giver.id),
                people=sorted(word.people),
                written_at=word.written_at,
                object_until=word.object_until,
                created_at=word.written_at,
                updated_at=word.updated_at,
            )
        )
        self._session.flush()

    def lock_latest(self, parcel_id: UUID) -> DeliveredByOurWord | None:
        newest = _newest_word(select(DeliveredByOurWordRow), parcel_id).with_for_update()
        found = self._session.scalars(newest.execution_options(populate_existing=True))
        row = found.one_or_none()
        return to_our_word(row) if row else None

    def who_wrote(self, parcel_id: UUID) -> Collection[UUID]:
        newest = _newest_word(select(DeliveredByOurWordRow.people), parcel_id)
        return self._session.scalars(newest).one_or_none() or ()

    def save(self, word: DeliveredByOurWord, expected_version: int) -> None:
        update_versioned(
            self._session,
            DeliveredByOurWordRow,
            word.id,
            reach=EVERYWHERE,
            expected_version=expected_version,
            new_version=word.version,
            values={
                "objected_at": word.objected_at,
                "objected": word.objected.value if word.objected else None,
                "undone_at": word.undone_at,
                "updated_at": word.updated_at,
            },
        )


def _newest_word(statement: Select[Any], parcel_id: UUID) -> Select[Any]:
    row = DeliveredByOurWordRow
    theirs = statement.where(row.parcel_id == parcel_id)
    newest = theirs.order_by(row.written_at.desc(), row.id.desc()).limit(1)
    found: Select[Any] = _all(newest, row)
    return found


def _exception_values(exception: CustodyException) -> dict[str, Any]:
    return {
        "status": exception.status.value,
        "reviewer_id": exception.reviewer_id,
        "ruling": exception.ruling.value if exception.ruling else None,
        "resolution": exception.resolution,
        "resolved_by": exception.resolved_by,
        "resolved_at": exception.resolved_at,
        "updated_at": exception.updated_at,
        "answer": exception.answer.value if exception.answer else None,
    }


def _scoped(table: Any) -> dict[str, Any]:
    return dict(within(select(table.id), table, EVERYWHERE).get_execution_options())


class RulesFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, moment: datetime) -> CustodyRules:
        def value(key: Any) -> int:
            return int(self._values.value(key, moment))

        return CustodyRules(
            rule=CustodySettings(
                clock_skew_ms=value(CUSTODY_CLOCK_SKEW_MINUTES) * 60_000,
                dispute_window_ms=DISPUTE_WINDOW // timedelta(milliseconds=1),
                pending_window_ms=value(CUSTODY_PENDING_WINDOW_HOURS) * 3_600_000,
            ),
            gap_alert=timedelta(hours=value(CUSTODY_GAP_ALERT_HOURS)),
            paper_max_age=timedelta(days=value(CUSTODY_PAPER_MAX_AGE_DAYS)),
            unconfirmed_alert=timedelta(hours=value(CUSTODY_UNCONFIRMED_ALERT_HOURS)),
            decide_within=timedelta(hours=value(CUSTODY_DECIDE_WITHIN_HOURS)),
            answer_locked_within=timedelta(minutes=value(GRANTS_LOCKED_ANSWER_MINUTES)),
            hear_within=timedelta(hours=value(DEVICES_HEAR_WITHIN_HOURS)),
            call_rider_within=timedelta(minutes=value(RIDERS_CALL_WITHIN_MINUTES)),
        )
