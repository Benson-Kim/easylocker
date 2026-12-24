from datetime import datetime
from uuid import UUID

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy import ColumnElement, and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql import column, table

from app.features.locations.domain.activation import ActivationRequest, RequestStatus
from app.features.locations.domain.location import Location
from app.features.locations.domain.schedule import Schedule
from app.features.locations.domain.terms import PointTerms
from app.features.locations.tables import (
    ActivationRequestRow,
    LocationRow,
    OpeningExceptionRow,
    OpeningHoursRow,
    PointTermsRow,
    details_columns,
    terms_columns,
    to_location,
    to_request,
    to_schedule,
    to_terms,
)
from app.features.settings.queries import LOCATIONS_INTERIM_ACTIVATION, SqlSettingValues
from app.shared.errors import Conflict, NotFound, StaleVersion
from app.shared.scope import Scope
from app.shared.tenancy import within
from app.shared.versioning import update_versioned

TIMEZONES = table("pg_timezone_names", column("name"))
_known_timezones: frozenset[str] = frozenset()


def _timezone_names(session: Session) -> frozenset[str]:
    global _known_timezones
    if not _known_timezones:
        _known_timezones = frozenset(session.scalars(select(TIMEZONES.c.name)))
    return _known_timezones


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
        return name in _timezone_names(self._session)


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
            values={**terms_columns(terms.agreed), "updated_at": terms.updated_at},
        )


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


class InterimActivationFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def is_allowed(self, at: datetime) -> bool:
        return self._values.value(LOCATIONS_INTERIM_ACTIVATION, at)


class NothingOnRecord:
    """Contracts, compliance records and devices have no tables yet, so nothing can be shown to
    be in order, and only two people together can open a location. Replace this when they do."""

    def unmet(self, location: Location, now: datetime) -> frozenset[str]:
        return frozenset({"active contract", "current compliance records"})
