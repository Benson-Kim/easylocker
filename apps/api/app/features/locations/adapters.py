from collections.abc import Sequence
from datetime import date, datetime
from uuid import UUID, uuid4
from zoneinfo import available_timezones

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.compliance.queries import (
    PaperKind,
    days_to_cover,
    has_paper,
    papers_a_place_lacks,
)
from app.features.locations.domain.activation import (
    BUSINESS_PERMIT,
    ActivationRequest,
    RequestStatus,
)
from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import Schedule
from app.features.locations.domain.terms import PointTerms
from app.features.locations.tables import (
    ActivationRequestRow,
    LocationRow,
    OpeningExceptionRow,
    OpeningHoursRow,
    OutageRow,
    PointTermsRow,
    details_columns,
    next_columns,
    terms_columns,
    to_location,
    to_request,
    to_schedule,
    to_terms,
)
from app.features.settings.queries import (
    LOCATIONS_INTERIM_ACTIVATION,
    POINTS_TERMS_NOTICE_DAYS,
    SqlSettingValues,
)
from app.shared.access import Permission
from app.shared.errors import Conflict, NotFound, StaleVersion
from app.shared.scope import Scope
from app.shared.standing import StillHold
from app.shared.tenancy import within
from app.shared.versioning import update_versioned

EVERY_LOCATION = Scope.all_organisations()


class SqlOutages:
    """An outage ends once, and the time it took is given back once."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def keep_open(
        self, location_id: UUID, now: datetime, *, told: bool, faulty: bool
    ) -> UUID | None:
        row = self._open(location_id)
        if row is None:
            row = OutageRow(id=uuid4(), location_id=location_id, started_at=now, people_told=False)
            self._session.add(row)
        is_news = told and not row.people_told
        row.people_told = row.people_told or told
        if faulty:
            row.fault_from, row.fault_until = row.fault_from or now, None
        elif row.fault_from is not None and row.fault_until is None:
            row.fault_until = now
        self._session.flush()
        return row.id if is_news else None

    def close(self, location_id: UUID, now: datetime) -> UUID | None:
        row = self._open(location_id)
        if row is None:
            return None
        row.ended_at = now
        if row.fault_from is not None and row.fault_until is None:
            row.fault_until = now
        self._session.flush()
        return row.id

    def is_owed(self, location_id: UUID) -> bool:
        """An outage goes on, or is over and nobody was given the time back yet."""
        owed = and_(OutageRow.location_id == location_id, OutageRow.time_returned_at.is_(None))
        found = select(OutageRow.id).where(owed).limit(1)
        return self._session.scalar(within(found, OutageRow, EVERY_LOCATION)) is not None

    def was_in_fault(self, location_id: UUID, moment: datetime) -> bool:
        row = OutageRow
        then = and_(
            row.location_id == location_id,
            row.fault_from <= moment,
            or_(row.fault_until.is_(None), row.fault_until > moment),
        )
        found = within(select(row.id), row, EVERY_LOCATION).where(then).limit(1)
        return self._session.scalar(found) is not None

    def take(self, outage_id: UUID) -> OutageRow | None:
        """Holds it. None when it goes on, or when the time was given back."""
        row = OutageRow
        over = and_(row.id == outage_id, row.ended_at.is_not(None), row.time_returned_at.is_(None))
        found = within(select(row).where(over), row, EVERY_LOCATION).with_for_update()
        return self._session.scalars(found).one_or_none()

    def settle(self, outage_id: UUID, now: datetime) -> None:
        row = self.take(outage_id)
        if row is not None:
            row.time_returned_at = now
            self._session.flush()

    def _open(self, location_id: UUID) -> OutageRow | None:
        goes_on = and_(OutageRow.location_id == location_id, OutageRow.ended_at.is_(None))
        found = within(select(OutageRow).where(goes_on), OutageRow, EVERY_LOCATION)
        return self._session.scalars(found.with_for_update()).one_or_none()


class SqlLocations:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, location: Location) -> None:
        self._session.add(
            LocationRow(
                id=location.id,
                organisation_id=location.organisation_id,
                kind=location.kind.value,
                code=location.code,
                **_changing_columns(location),
                version=location.version,
                created_at=location.created_at,
            )
        )
        try:
            self._session.flush()
        except IntegrityError as error:
            if isinstance(error.orig, UniqueViolation):
                raise Conflict(
                    "Another location of this organisation has that code.",
                    code="location_code_taken",
                ) from None
            if isinstance(error.orig, ForeignKeyViolation):
                raise NotFound("Organisation not found.") from None
            raise

    def find(self, scope: Scope, location_id: UUID) -> Location | None:
        return self._load(scope, location_id, locked=False)

    def find_locked(self, scope: Scope, location_id: UUID) -> Location | None:
        return self._load(scope, location_id, locked=True)

    def _load(self, scope: Scope, location_id: UUID, *, locked: bool) -> Location | None:
        statement = within(
            select(LocationRow).where(LocationRow.id == location_id), LocationRow, scope
        ).execution_options(populate_existing=True)
        if locked:
            statement = statement.with_for_update()
        row = self._session.scalars(statement).one_or_none()
        return to_location(row) if row else None

    def save(self, scope: Scope, location: Location, expected_version: int) -> None:
        update_versioned(
            self._session,
            LocationRow,
            location.id,
            reach=scope,
            expected_version=expected_version,
            new_version=location.version,
            values=_changing_columns(location),
        )

    def knows_timezone(self, name: str) -> bool:
        return name in available_timezones()


def _changing_columns(location: Location) -> dict[str, object]:
    return {
        **details_columns(location.details),
        "status": location.status.value,
        "contract_id": location.contract_id,
        "last_contact_at": location.last_contact_at,
        "schedule_version": location.schedule_version,
        "updated_at": location.updated_at,
    }


class SqlSchedules:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, location_id: UUID, version: int, schedule: Schedule, now: datetime) -> None:
        self._session.add_all(
            OpeningHoursRow(
                location_id=location_id,
                schedule_version=version,
                weekday=item.weekday,
                opens=item.hours.opens,
                closes=item.hours.closes,
                created_at=now,
            )
            for item in schedule.weekly
        )
        self._session.add_all(
            OpeningExceptionRow(
                location_id=location_id,
                schedule_version=version,
                on_date=item.on_date,
                closed=item.hours is None,
                opens=item.hours.opens if item.hours else None,
                closes=item.hours.closes if item.hours else None,
                created_at=now,
            )
            for item in schedule.exceptions
        )

    def of(self, location: Location) -> Schedule:
        weekly = select(OpeningHoursRow).where(
            OpeningHoursRow.location_id == location.id,
            OpeningHoursRow.schedule_version == location.schedule_version,
        )
        exceptions = select(OpeningExceptionRow).where(
            OpeningExceptionRow.location_id == location.id,
            OpeningExceptionRow.schedule_version == location.schedule_version,
        )
        return to_schedule(self._session.scalars(weekly), self._session.scalars(exceptions))


class SqlTermsOfLocations:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, terms: PointTerms) -> None:
        self._session.add(
            PointTermsRow(
                id=terms.id,
                location_id=terms.location_id,
                **terms_columns(terms.agreed),
                version=terms.version,
                created_at=terms.created_at,
                updated_at=terms.updated_at,
            )
        )
        try:
            self._session.flush()
        except IntegrityError as error:
            if isinstance(error.orig, UniqueViolation):
                raise StaleVersion from None
            raise

    def of(self, location_id: UUID) -> PointTerms | None:
        reach = PointTermsRow.location_id == location_id
        row = self._session.scalars(
            within(select(PointTermsRow), PointTermsRow, reach).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        return to_terms(row) if row else None

    def save(self, terms: PointTerms, expected_version: int) -> None:
        update_versioned(
            self._session,
            PointTermsRow,
            terms.id,
            reach=PointTermsRow.location_id == terms.location_id,
            expected_version=expected_version,
            new_version=terms.version,
            values={
                **terms_columns(terms.agreed),
                **next_columns(terms),
                "updated_at": terms.updated_at,
            },
        )


def terms_to_start(session: Session, by: date) -> Sequence[UUID]:
    """Locations with approved terms that start by this day."""
    row = PointTermsRow
    due = and_(row.next_approved_by.is_not(None), row.next_effective_from <= by)
    found = within(select(row.location_id).where(due), row, EVERY_LOCATION)
    return session.scalars(found.order_by(row.location_id)).all()


class NoticeFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def days(self, at: datetime) -> int:
        return self._values.value(POINTS_TERMS_NOTICE_DAYS, at)


class SqlActivationRequests:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, request: ActivationRequest) -> None:
        self._session.add(
            ActivationRequestRow(
                id=request.id,
                organisation_id=request.organisation_id,
                location_id=request.location_id,
                location_version=request.location_version,
                waived=list(request.waived),
                reason=request.reason,
                requested_by=request.requested_by,
                status=request.status.value,
                version=request.version,
                created_at=request.created_at,
                updated_at=request.updated_at,
            )
        )
        self._session.flush()

    def find(self, scope: Scope, request_id: UUID) -> ActivationRequest | None:
        return self._one(scope, ActivationRequestRow.id == request_id)

    def open_for(self, location_id: UUID) -> ActivationRequest | None:
        return self._one(
            Scope.all_organisations(),
            and_(
                ActivationRequestRow.location_id == location_id,
                ActivationRequestRow.status == RequestStatus.OPEN.value,
            ),
        )

    def _one(self, scope: Scope, wanted: ColumnElement[bool]) -> ActivationRequest | None:
        statement = within(
            select(ActivationRequestRow).where(wanted), ActivationRequestRow, scope
        ).execution_options(populate_existing=True)
        row = self._session.scalars(statement).one_or_none()
        return to_request(row) if row else None

    def save(self, request: ActivationRequest, expected_version: int) -> None:
        update_versioned(
            self._session,
            ActivationRequestRow,
            request.id,
            reach=Scope.all_organisations(),
            expected_version=expected_version,
            new_version=request.version,
            values={
                "status": request.status.value,
                "decided_by": request.decided_by,
                "decided_at": request.decided_at,
                "updated_at": request.updated_at,
            },
        )


class StandingNow:
    def __init__(self, session: Session, still_hold: StillHold) -> None:
        self._session = session
        self._still_hold = still_hold

    def still_may(self, person_id: UUID, permission: Permission) -> bool:
        return self._still_hold(self._session, [person_id], permission)


class InterimActivationFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def is_allowed(self, at: datetime) -> bool:
        return self._values.value(LOCATIONS_INTERIM_ACTIVATION, at)


PAPER_NAMES = {
    PaperKind.BUSINESS_PERMIT: BUSINESS_PERMIT,
    PaperKind.HOSTING_AGREEMENT: "hosting agreement",
}


class PermitsOnFile:
    def __init__(self, session: Session) -> None:
        self._session = session

    def covers(self, location_id: UUID, now: datetime) -> bool:
        days = days_to_cover(self._session, now)
        return has_paper(self._session, PaperKind.BUSINESS_PERMIT, location_id, days)


class PapersOnFile:
    """What a location still has to have on file before it opens, by name."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def unmet(self, location: Location, now: datetime) -> frozenset[str]:
        lacks = papers_a_place_lacks(self._session, location.id, now)
        return frozenset(PAPER_NAMES[kind] for kind in lacks)
