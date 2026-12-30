from collections.abc import Sequence
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, and_, case, exists, func, or_, select
from sqlalchemy.orm import Session

from app.features.settings.queries import (
    DELIVERY_HOURS_BETWEEN_ATTEMPTS,
    PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES,
    VISITS_CALLS,
    VISITS_NEAR_METRES,
    VISITS_ONE_STOP_METRES,
    VISITS_ONE_STOP_MINUTES,
    VISITS_WAIT_MINUTES,
    SqlSettingValues,
)
from app.features.visits.domain import Pay, Stop, StopTerms, Tries, Visit, Whose
from app.features.visits.tables import DoorVisitRow
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.versioning import update_versioned
from easylocker_rules import VisitFacts, VisitTerms

EVERY_VISIT = Scope.all_organisations()
MINUTE_MS = 60_000
AT_ONE_STOP = 200


class SqlVisits:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, visit: Visit) -> None:
        whose, stop, facts = visit.whose, visit.stop, visit.stop.facts
        self._session.add(
            DoorVisitRow(
                id=visit.id,
                device_event_id=visit.device_event_id,
                parcel_id=whose.parcel_id,
                seller_organisation_id=whose.seller_organisation_id,
                rider_id=whose.rider_id,
                carrier_organisation_id=whose.carrier_organisation_id,
                visit_id=stop.visit_id,
                reason=stop.reason,
                left_because=stop.left_because,
                arrived_at=stop.believable_arrival,
                ended_at=stop.ended_at,
                waited_ms=facts.waited_ms if facts else None,
                has_number=facts.has_number if facts else None,
                calls=[dict(call) for call in stop.calls],
                distance_m=facts.distance_m if facts else None,
                accuracy_m=facts.accuracy_m if facts else None,
                evidence=[dict(item) for item in stop.evidence],
                tries=visit.tries.value,
                pay=visit.pay.value,
                missing=list(visit.missing),
                paid_with=visit.paid_with,
                version=visit.version,
                created_at=visit.created_at,
                updated_at=visit.updated_at,
            )
        )
        self._session.flush()

    def parcel_of(self, visit_id: UUID) -> UUID | None:
        statement = select(DoorVisitRow.parcel_id).where(DoorVisitRow.id == visit_id)
        return self._session.scalars(within(statement, DoorVisitRow, EVERY_VISIT)).one_or_none()

    def get(self, visit_id: UUID) -> Visit | None:
        statement = within(
            select(DoorVisitRow).where(DoorVisitRow.id == visit_id), DoorVisitRow, EVERY_VISIT
        )
        row = self._session.scalars(
            statement.with_for_update().execution_options(populate_existing=True)
        ).one_or_none()
        return _to_visit(row) if row else None

    def save(self, visit: Visit, expected_version: int) -> None:
        update_versioned(
            self._session,
            DoorVisitRow,
            visit.id,
            reach=EVERY_VISIT,
            expected_version=expected_version,
            new_version=visit.version,
            values={
                "tries": visit.tries.value,
                "pay": visit.pay.value,
                "paid_with": visit.paid_with,
                "decided_by": visit.decided_by,
                "decided_at": visit.decided_at,
                "decided_because": visit.decided_because,
                "updated_at": visit.updated_at,
            },
        )

    def counted_near(self, parcel_id: UUID, at: datetime, between: timedelta) -> bool:
        counted = DoorVisitRow.tries.in_([Tries.USED.value, Tries.KEPT.value])
        return self._any(_near(parcel_id, at, between), counted)

    def one_at_a_time(self, rider_id: UUID) -> None:
        name = func.hashtextextended(f"visit-pay/{rider_id}", 0)
        self._session.execute(select(func.pg_advisory_xact_lock(name)))

    def paid_near(self, visit: Visit, between: timedelta) -> Visit | None:
        row = DoorVisitRow
        found = self._found(
            _near(visit.whose.parcel_id, visit.stop.ended_at, between),
            row.rider_id == visit.whose.rider_id,
            row.id != visit.id,
            row.pay == Pay.DUE.value,
        )
        return found[0] if found else None

    def around(self, visit: Visit, pause: timedelta) -> Sequence[Visit]:
        row, stop = DoorVisitRow, visit.stop
        began = stop.believable_arrival or stop.ended_at
        about_then = and_(
            row.ended_at >= began - pause,
            func.coalesce(row.arrived_at, row.ended_at) <= stop.ended_at + pause,
        )
        return self._found(
            row.rider_id == visit.whose.rider_id,
            row.parcel_id != visit.whose.parcel_id,
            row.pay.in_([Pay.DUE.value, Pay.LOOK.value]),
            or_(row.visit_id == stop.visit_id, about_then) if stop.visit_id else about_then,
        )

    def paid_with(self, visit_id: UUID) -> Sequence[Visit]:
        return self._found(DoorVisitRow.paid_with == visit_id)

    def _found(self, *wanted: ColumnElement[bool]) -> list[Visit]:
        row = DoorVisitRow
        is_paid = case((row.pay == Pay.DUE.value, 0), else_=1)
        statement = within(select(row).where(*wanted), row, EVERY_VISIT)
        statement = statement.order_by(is_paid, row.ended_at, row.id).limit(AT_ONE_STOP)
        rows = self._session.scalars(statement.execution_options(populate_existing=True))
        return [_to_visit(found) for found in rows]

    def _any(self, *wanted: ColumnElement[bool]) -> bool:
        return bool(
            self._session.scalar(within(select(exists().where(*wanted)), DoorVisitRow, EVERY_VISIT))
        )


def _near(parcel_id: UUID, at: datetime, between: timedelta) -> ColumnElement[bool]:
    row = DoorVisitRow
    return and_(
        row.parcel_id == parcel_id, row.ended_at > at - between, row.ended_at < at + between
    )


def _to_visit(row: DoorVisitRow) -> Visit:
    facts = None
    if row.waited_ms is not None and row.has_number is not None:
        facts = VisitFacts(
            row.waited_ms, len(row.calls), row.has_number, row.distance_m, row.accuracy_m
        )
    return Visit(
        id=row.id,
        device_event_id=row.device_event_id,
        whose=Whose(
            row.parcel_id, row.seller_organisation_id, row.rider_id, row.carrier_organisation_id
        ),
        stop=Stop(
            row.reason,
            row.ended_at,
            row.visit_id,
            row.arrived_at,
            row.left_because,
            facts,
            tuple(row.calls),
            tuple(row.evidence),
        ),
        tries=Tries(row.tries),
        pay=Pay(row.pay),
        missing=tuple(row.missing),
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        decided_because=row.decided_because,
        paid_with=row.paid_with,
    )


class TermsFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, moment: datetime) -> VisitTerms:
        value = self._values.value
        return VisitTerms(
            value(VISITS_WAIT_MINUTES, moment) * MINUTE_MS,
            value(VISITS_CALLS, moment),
            value(PAY_ON_DELIVERY_WAIT_OR_LEAVE_MINUTES, moment) * MINUTE_MS,
            value(VISITS_NEAR_METRES, moment),
        )

    def between(self, moment: datetime) -> timedelta:
        return timedelta(hours=self._values.value(DELIVERY_HOURS_BETWEEN_ATTEMPTS, moment))

    def of_a_stop(self, moment: datetime) -> StopTerms:
        value = self._values.value
        return StopTerms(
            value(VISITS_ONE_STOP_METRES, moment),
            timedelta(minutes=value(VISITS_ONE_STOP_MINUTES, moment)),
        )
