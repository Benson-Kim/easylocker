from sqlalchemy.orm import Session

from app.features.locations.adapters import (
    NothingOnRecord,
    SqlLocations,
    SqlSchedules,
    SqlTermsOfLocations,
)
from app.features.locations.commands import LocationCommands, LocationSpaces
from app.features.locations.policy import LocationPolicy
from app.features.locations.ports import ActivationRequirements
from app.features.locations.queries import LocationQueries
from app.shared.uow import UnitOfWork


def location_commands(
    uow: UnitOfWork, requirements: ActivationRequirements | None = None
) -> LocationCommands:
    return LocationCommands(
        uow.context,
        SqlLocations(uow.session),
        SqlSchedules(uow.session),
        SqlTermsOfLocations(uow.session),
        requirements or NothingOnRecord(),
        uow.audit,
        LocationPolicy(),
    )


def location_spaces(uow: UnitOfWork) -> LocationSpaces:
    return LocationSpaces(
        uow.context, SqlLocations(uow.session), SqlTermsOfLocations(uow.session), uow.audit
    )


def location_queries(session: Session) -> LocationQueries:
    return LocationQueries(session, LocationPolicy())
