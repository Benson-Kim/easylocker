from uuid import UUID

from sqlalchemy.orm import Session

from app.features.capacity.adapters import (
    LocationsToDrain,
    ReservationTimeFromSettings,
    SpacesOfLocations,
    SqlHolds,
)
from app.features.capacity.commands import CapacityCommands, DrainLocations
from app.features.capacity.policy import CapacityPolicy
from app.features.capacity.queries import CapacityQueries, DestinationQueries, due_locations
from app.features.locations.wiring import location_commands, location_queries, location_spaces
from app.features.settings.queries import SqlSettingValues
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.uow import Transactions, UnitOfWork

DUE_AT_ONCE = 100


def capacity_commands(uow: UnitOfWork) -> CapacityCommands:
    return CapacityCommands(
        uow.context,
        SqlHolds(uow.session),
        SpacesOfLocations(location_spaces(uow)),
        ReservationTimeFromSettings(SqlSettingValues(uow.session)),
        uow.audit,
        uow.outbox,
    )


def drain_locations(uow: UnitOfWork) -> DrainLocations:
    return DrainLocations(
        LocationsToDrain(location_commands(uow)),
        SpacesOfLocations(location_spaces(uow)),
        SqlHolds(uow.session),
    )


def capacity_queries(session: Session) -> CapacityQueries:
    return CapacityQueries(session, location_queries(session))


def destination_queries(session: Session) -> DestinationQueries:
    return DestinationQueries(session, CapacityPolicy())


def release_expired(transactions: Transactions, clock: Clock) -> int:
    """One transaction for each location. Two workers may run it at once: the second finds
    nothing left to release."""

    def due() -> list[UUID]:
        with transactions.sessions() as session:
            return due_locations(session, clock.now(), DUE_AT_ONCE)

    released = 0
    for location_id in due():
        with transactions.begin(job_context(clock)) as uow:
            released += capacity_commands(uow).expire_at(location_id)
    return released


RELEASE_EXPIRED = Job("capacity.release_expired", release_expired)
