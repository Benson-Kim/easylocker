from collections.abc import Collection, Mapping, Sequence
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.messages.domain.failure import Failure, Unsent
from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.message import (
    About,
    Attempt,
    AttemptStatus,
    MessageStatus,
    OutgoingMessage,
    Report,
)
from app.features.messages.domain.routes import Route
from app.features.messages.ports import Preference
from app.features.messages.tables import (
    EarlyReportRow,
    MessageAttemptRow,
    MessageOutageRow,
    MessagePreferenceRow,
    MessageRouteRow,
    MessageRow,
)
from app.shared.secret import Secret
from app.shared.sensitive import refuse_sensitive
from app.shared.tenancy import SCOPED, within
from app.shared.versioning import update_versioned

DAYS = frozenset({"day"})
MOMENTS = frozenset({"until", "said_at"})
JUDGED_AT_ONCE = 20
JUDGED_SINCE = timedelta(hours=1)
FORGOTTEN_AT_ONCE = 1000


def _own(table: type[Any]) -> dict[str, Any]:
    """States the scope of an insert, which names only the row it writes."""
    return {SCOPED: frozenset({table.__table__})}


def _kept(fields: Mapping[str, Any]) -> dict[str, Any]:
    refuse_sensitive(fields, "the fields of a message")
    return {
        name: value.isoformat() if isinstance(value, date | datetime) else value
        for name, value in fields.items()
    }


def read_fields(kept: Mapping[str, Any]) -> dict[str, Any]:
    def value_of(name: str, value: Any) -> Any:
        if value is None:
            return None
        if name in DAYS:
            return date.fromisoformat(value)
        return datetime.fromisoformat(value) if name in MOMENTS else value

    return {name: value_of(name, value) for name, value in kept.items()}


def _changing(message: OutgoingMessage) -> dict[str, Any]:
    return {
        "status": message.status.value,
        "language": message.language.value,
        "template_version": message.template_version,
        "fields": _kept(message.fields),
        "text": message.text,
        "unsent": message.unsent.value if message.unsent else None,
        "not_before": message.not_before,
        "stuck_since": message.stuck_since,
        "delivered_at": message.delivered_at,
        "updated_at": message.updated_at,
    }


def _attempt_values(attempt: Attempt) -> dict[str, Any]:
    return {
        "status": attempt.status.value,
        "reference": attempt.reference,
        "parts": attempt.parts,
        "because": attempt.because.value if attempt.because else None,
        "answered_at": attempt.answered_at,
        "reported_at": attempt.reported_at,
    }


class SqlMessages:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def add(self, message: OutgoingMessage) -> bool:
        about = message.about
        added = self._session.execute(
            insert(MessageRow)
            .values(
                id=message.id,
                version=message.version,
                key=message.key,
                kind=message.kind.value,
                parcel_id=about.parcel_id,
                also_about=list(about.also),
                seller_id=about.seller_id,
                person_id=about.person_id,
                grant_id=about.grant_id,
                created_at=message.created_at,
                **_changing(message),
            )
            .on_conflict_do_nothing(index_elements=["key"])
            .returning(MessageRow.id)
            .execution_options(**_own(MessageRow))
        )
        return added.first() is not None

    def lock(self, message_id: UUID) -> OutgoingMessage | None:
        return self._one(MessageRow.id == message_id)

    def with_key(self, key: str) -> OutgoingMessage | None:
        return self._one(MessageRow.key == key)

    def with_reference(self, provider: str, reference: str) -> tuple[OutgoingMessage, UUID] | None:
        row = MessageAttemptRow
        named = and_(row.provider == provider, row.reference == reference)
        found = self._session.execute(
            within(select(row.message_id, row.id), row, named)
        ).one_or_none()
        message = self.lock(found.message_id) if found else None
        return (message, found.id) if found and message else None

    def is_taken(self, provider: str, reference: str) -> bool:
        row = MessageAttemptRow
        named = and_(row.provider == provider, row.reference == reference)
        return self._session.scalar(within(select(row.id), row, named)) is not None

    def newest_for_grant(self, grant_id: UUID, person_id: UUID | None) -> OutgoingMessage | None:
        row = MessageRow
        same = and_(row.grant_id == grant_id, row.person_id.is_not_distinct_from(person_id))
        newest = self._session.scalar(
            within(select(row.id), row, same).order_by(row.created_at.desc(), row.id).limit(1)
        )
        return self._loaded(newest) if newest else None

    def _one(self, wanted: Any) -> OutgoingMessage | None:
        found = self._session.scalar(
            within(select(MessageRow.id), MessageRow, wanted).with_for_update()
        )
        return self._loaded(found) if found else None

    def _loaded(self, message_id: UUID) -> OutgoingMessage:
        """Read after the lock, so it holds what the one before us has written."""
        one = MessageRow.id == message_id
        row = self._session.scalars(
            within(select(MessageRow), MessageRow, one).execution_options(populate_existing=True)
        ).one()
        mine = MessageAttemptRow.message_id == message_id
        attempts = self._session.scalars(
            within(select(MessageAttemptRow), MessageAttemptRow, mine)
            .order_by(MessageAttemptRow.number)
            .execution_options(populate_existing=True)
        )
        return to_message(row, attempts.all())

    def save(self, message: OutgoingMessage, expected_version: int) -> None:
        update_versioned(
            self._session,
            MessageRow,
            message.id,
            reach=MessageRow.id == message.id,
            expected_version=expected_version,
            new_version=message.version,
            values=_changing(message),
        )
        for attempt in message.attempts:
            values = _attempt_values(attempt)
            statement = insert(MessageAttemptRow).values(
                id=attempt.id,
                message_id=message.id,
                number=attempt.number,
                provider=attempt.provider,
                number_ends_in=attempt.number_ends_in,
                started_at=attempt.started_at,
                **values,
            )
            self._session.execute(
                statement.on_conflict_do_update(
                    index_elements=["id"], set_=values
                ).execution_options(**_own(MessageAttemptRow))
            )

    def arrived_of_latest(self, provider: str, *, due_before: datetime) -> tuple[int, int]:
        row = MessageAttemptRow
        judged = and_(
            row.provider == provider,
            row.started_at <= due_before,
            row.started_at > due_before - JUDGED_SINCE,
            row.status.in_(
                [
                    AttemptStatus.DELIVERED.value,
                    AttemptStatus.FAILED.value,
                    AttemptStatus.UNKNOWN.value,
                ]
            ),
        )
        latest = (
            within(select(row.status), row, judged)
            .order_by(row.started_at.desc())
            .limit(JUDGED_AT_ONCE)
        )
        found = self._session.scalars(latest).all()
        heard = [status for status in found if status != AttemptStatus.UNKNOWN.value]
        return len(heard), len(found)

    def stuck_since(self, before: datetime) -> datetime | None:
        row = MessageRow
        oldest = select(func.min(row.stuck_since)).where(row.stuck_since <= before)
        waiting = row.status == MessageStatus.WAITING.value
        found: datetime | None = self._session.scalar(within(oldest, row, waiting))
        return found

    def last_told(
        self, parcel_ids: Collection[UUID], kind: Kind
    ) -> Mapping[UUID, tuple[date, int]]:
        if not parcel_ids:
            return {}
        row, ids = MessageRow, list(parcel_ids)
        concerned = or_(row.parcel_id.in_(ids), row.also_about.overlap(ids))
        statement = select(row.parcel_id, row.also_about, row.fields["day"].astext.label("day"))
        told: dict[UUID, tuple[date, int]] = {}
        found = self._session.execute(
            within(statement.where(row.kind == kind.value), row, concerned)
        )
        for first, others, day in found:
            for parcel_id in (first, *others):
                last, count = told.get(parcel_id, (date.min, 0))
                told[parcel_id] = max(last, date.fromisoformat(day)), count + 1
        return told


def to_message(row: MessageRow, attempts: Sequence[MessageAttemptRow]) -> OutgoingMessage:
    return OutgoingMessage(
        id=row.id,
        key=row.key,
        kind=Kind(row.kind),
        about=About(
            row.parcel_id, tuple(row.also_about), row.seller_id, row.person_id, row.grant_id
        ),
        language=Language(row.language),
        created_at=row.created_at,
        updated_at=row.updated_at,
        not_before=row.not_before,
        status=MessageStatus(row.status),
        fields=read_fields(row.fields),
        text=row.text,
        template_version=row.template_version,
        unsent=Unsent(row.unsent) if row.unsent else None,
        stuck_since=row.stuck_since,
        delivered_at=row.delivered_at,
        version=row.version,
        attempts=[to_attempt(attempt) for attempt in attempts],
    )


def to_attempt(row: MessageAttemptRow) -> Attempt:
    return Attempt(
        id=row.id,
        number=row.number,
        provider=row.provider,
        started_at=row.started_at,
        status=AttemptStatus(row.status),
        reference=row.reference,
        number_ends_in=row.number_ends_in,
        parts=row.parts,
        because=Failure(row.because) if row.because else None,
        answered_at=row.answered_at,
        reported_at=row.reported_at,
    )


class SqlRoutes:
    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, providers: Sequence[str]) -> Sequence[Route]:
        rows = self._session.scalars(
            select(MessageRouteRow)
            .where(MessageRouteRow.provider.in_(providers))
            .execution_options(populate_existing=True)
        )
        known = {row.provider: _to_route(row) for row in rows}
        return [known.get(provider) or Route(provider) for provider in providers]

    def lock(self, provider: str) -> Route:
        row = self._session.scalars(
            select(MessageRouteRow)
            .where(MessageRouteRow.provider == provider)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        return _to_route(row) if row else Route(provider)

    def save(self, route: Route, now: datetime) -> None:
        values = {
            "faults": route.faults,
            "rests_until": route.rests_until,
            "distrusted_until": route.distrusted_until,
            "because": route.because.value if route.because else None,
            "updated_at": now,
        }
        statement = insert(MessageRouteRow).values(
            id=uuid4(), provider=route.provider, created_at=now, **values
        )
        self._session.execute(
            statement.on_conflict_do_update(index_elements=["provider"], set_=values)
        )


def _to_route(row: MessageRouteRow) -> Route:
    return Route(
        row.provider,
        row.faults,
        row.rests_until,
        row.distrusted_until,
        Failure(row.because) if row.because else None,
    )


class SqlEarlyReports:
    def __init__(self, session: Session) -> None:
        self._session = session

    def keep(self, provider: str, report: Report, now: datetime) -> None:
        because = report.because.value if report.because else None
        statement = insert(EarlyReportRow).values(
            id=uuid4(),
            provider=provider,
            reference=report.reference,
            because=because,
            created_at=now,
        )
        if report.arrived:
            statement = statement.on_conflict_do_update(
                index_elements=["provider", "reference"], set_={"because": None}
            )
        else:
            statement = statement.on_conflict_do_nothing(index_elements=["provider", "reference"])
        self._session.execute(statement)

    def take(self, provider: str, reference: str) -> Report | None:
        row = EarlyReportRow
        found = self._session.execute(
            delete(row)
            .where(row.provider == provider, row.reference == reference)
            .returning(row.because)
        ).one_or_none()
        if found is None:
            return None
        return Report(reference, Failure(found.because) if found.because else None)

    def forget_before(self, moment: datetime) -> int:
        row = EarlyReportRow
        old = select(row.id).where(row.created_at < moment).limit(FORGOTTEN_AT_ONCE)
        gone = self._session.execute(delete(row).where(row.id.in_(old)).returning(row.id))
        return len(gone.all())


class SqlOutages:
    def __init__(self, session: Session) -> None:
        self._session = session

    def begin(self, since: datetime, now: datetime) -> bool:
        statement = insert(MessageOutageRow).values(id=uuid4(), began_at=since, created_at=now)
        begun = self._session.execute(
            statement.on_conflict_do_nothing().returning(MessageOutageRow.id)
        )
        return begun.first() is not None

    def end(self, now: datetime) -> datetime | None:
        row = MessageOutageRow
        return self._session.scalar(
            update(row)
            .where(row.ended_at.is_(None))
            .values(ended_at=now)
            .returning(row.began_at)
            .execution_options(synchronize_session=False)
        )


class SqlPreferences:
    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, phone: Secret) -> Preference | None:
        row = MessagePreferenceRow
        found = self._session.execute(
            within(select(row.language, row.stopped), row, row.phone == phone.reveal())
        ).one_or_none()
        if found is None:
            return None
        return Preference(Language(found.language), frozenset(map(Kind, found.stopped)))

    def save(self, phone: Secret, preference: Preference, now: datetime) -> None:
        values = {
            "language": preference.language.value,
            "stopped": sorted(kind.value for kind in preference.stopped),
            "updated_at": now,
        }
        statement = insert(MessagePreferenceRow).values(
            id=uuid4(), phone=phone.reveal(), created_at=now, **values
        )
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=["phone"], set_=values
            ).execution_options(**_own(MessagePreferenceRow))
        )
