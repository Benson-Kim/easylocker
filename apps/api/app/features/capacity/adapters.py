from datetime import datetime, timedelta
from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy import ColumnElement, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.capacity.domain.hold import CapacityHold, PassingParcel, Space
from app.features.capacity.tables import CapacityHoldRow, PassingParcelRow, to_hold, to_passing
from app.features.locations.commands import LocationCommands, LocationSpaces, LocationStep
from app.features.settings.queries import (
    CAPACITY_RESERVATION_HOURS,
    Placement,
    SqlSettingValues,
)
from app.shared.errors import Conflict
from app.shared.tenancy import within


class SqlHolds:
    def __init__(self, session: Session) -> None:
        self._session = session

    def active_of(self, parcel_id: UUID) -> CapacityHold | None:
        return next(iter(self._held(CapacityHoldRow.parcel_id == parcel_id)), None)

    def passing_of(self, parcel_id: UUID) -> PassingParcel | None:
        mine = PassingParcelRow.parcel_id == parcel_id
        row = self._session.scalar(
            within(select(PassingParcelRow), PassingParcelRow, mine)
            .where(PassingParcelRow.left_at.is_(None))
            .execution_options(populate_existing=True)
        )
        return to_passing(row) if row else None

    def count_active(self, location_id: UUID, size_class: str, at: datetime) -> int:
        held = self._count(
            CapacityHoldRow.location_id == location_id,
            CapacityHoldRow.size_class == size_class,
            or_(CapacityHoldRow.expires_at.is_(None), CapacityHoldRow.expires_at > at),
        )
        return held + self._count_passing(location_id)

    def count_inside(self, location_id: UUID) -> int:
        held = self._count(CapacityHoldRow.location_id == location_id)
        return held + self._count_passing(location_id)

    def expired_at(self, location_id: UUID, at: datetime) -> list[CapacityHold]:
        return self._held(
            CapacityHoldRow.location_id == location_id, CapacityHoldRow.expires_at <= at
        )

    def add(self, hold: CapacityHold) -> None:
        self._session.add(
            CapacityHoldRow(
                id=hold.id,
                parcel_id=hold.parcel_id,
                location_id=hold.location_id,
                size_class=hold.size_class,
                created_at=hold.created_at,
                **_changing_columns(hold),
            )
        )
        try:
            self._session.flush()
        except IntegrityError as error:
            if isinstance(error.orig, UniqueViolation):
                raise Conflict(
                    "The parcel already has a place.", code="parcel_already_held"
                ) from None
            raise

    def save(self, hold: CapacityHold) -> None:
        one = CapacityHoldRow.id == hold.id
        self._session.execute(
            within(update(CapacityHoldRow), CapacityHoldRow, one)
            .values(**_changing_columns(hold))
            .execution_options(synchronize_session=False)
        )

    def add_passing(self, parcel: PassingParcel) -> None:
        self._session.add(
            PassingParcelRow(
                id=parcel.id,
                parcel_id=parcel.parcel_id,
                location_id=parcel.location_id,
                left_at=parcel.left_at,
                created_at=parcel.created_at,
                updated_at=parcel.updated_at,
            )
        )
        self._session.flush()

    def save_passing(self, parcel: PassingParcel) -> None:
        one = PassingParcelRow.id == parcel.id
        self._session.execute(
            within(update(PassingParcelRow), PassingParcelRow, one)
            .values(left_at=parcel.left_at, updated_at=parcel.updated_at)
            .execution_options(synchronize_session=False)
        )

    def _count_passing(self, location_id: UUID) -> int:
        here = PassingParcelRow.location_id == location_id
        statement = select(func.count()).select_from(PassingParcelRow)
        found = self._session.scalar(
            within(statement, PassingParcelRow, here).where(PassingParcelRow.left_at.is_(None))
        )
        return found or 0

    def _held(
        self, condition: ColumnElement[bool], *more: ColumnElement[bool]
    ) -> list[CapacityHold]:
        statement = within(select(CapacityHoldRow), CapacityHoldRow, condition)
        rows = self._session.scalars(
            statement.where(CapacityHoldRow.released_at.is_(None), *more).execution_options(
                populate_existing=True
            )
        )
        return [to_hold(row) for row in rows]

    def _count(self, condition: ColumnElement[bool], *more: ColumnElement[bool]) -> int:
        statement = within(
            select(func.count()).select_from(CapacityHoldRow), CapacityHoldRow, condition
        )
        found = self._session.scalar(statement.where(CapacityHoldRow.released_at.is_(None), *more))
        return found or 0


def _changing_columns(hold: CapacityHold) -> dict[str, object]:
    return {
        "kind": hold.kind.value,
        "expires_at": hold.expires_at,
        "released_at": hold.released_at,
        "updated_at": hold.updated_at,
    }


class SpacesOfLocations:
    def __init__(self, spaces: LocationSpaces) -> None:
        self._spaces = spaces

    def lock(self, location_id: UUID) -> Space | None:
        found = self._spaces.lock(location_id)
        if found is None:
            return None
        return Space.counted(
            accepts_new_parcels=found.accepts_new_parcels,
            has_a_permit=found.has_a_permit,
            max_parcel=found.max_parcel,
            max_parcels=found.max_parcels,
        )

    def close_if_drained(self, location_id: UUID, parcels_inside: int) -> bool:
        return self._spaces.close_if_drained(location_id, parcels_inside)


class LocationsToDrain:
    def __init__(self, commands: LocationCommands) -> None:
        self._commands = commands

    def permit(self, location_id: UUID) -> None:
        self._commands.permit_operate(location_id)

    def drain(self, location_id: UUID, version: int) -> None:
        self._commands.drain(LocationStep(location_id, version))


class ReservationTimeFromSettings:
    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values

    def at(self, location_id: UUID, now: datetime) -> timedelta:
        placement = Placement(location_id=location_id)
        return timedelta(hours=self._values.value(CAPACITY_RESERVATION_HOURS, now, placement))
