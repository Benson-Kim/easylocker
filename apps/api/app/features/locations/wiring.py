from sqlalchemy.orm import Session

from app.features.locations.adapters import (
    InterimActivationFromSettings,
    NothingOnRecord,
    SqlActivationRequests,
    SqlLocations,
    SqlOutages,
    SqlSchedules,
    SqlTermsOfLocations,
)
from app.features.locations.commands import (
    InterimActivationCommands,
    LocationCommands,
    LocationSpaces,
)
from app.features.locations.commands.readiness import Readiness
from app.features.locations.policy import LocationPolicy
from app.features.locations.ports import ActivationRequirements
from app.features.locations.queries import ActivationRequestQueries, LocationQueries
from app.features.settings.queries import SqlSettingValues
from app.shared.uow import UnitOfWork


def _readiness(uow: UnitOfWork, requirements: ActivationRequirements | None) -> Readiness:
    return Readiness(
        uow.context,
        SqlSchedules(uow.session),
        SqlTermsOfLocations(uow.session),
        requirements or NothingOnRecord(),
    )


def location_commands(
    uow: UnitOfWork, requirements: ActivationRequirements | None = None
) -> LocationCommands:
    return LocationCommands(
        uow.context,
        SqlLocations(uow.session),
        SqlSchedules(uow.session),
        SqlTermsOfLocations(uow.session),
        _readiness(uow, requirements),
        SqlOutages(uow.session),
        uow.audit,
        uow.outbox,
        LocationPolicy(),
    )


def outages(session: Session) -> SqlOutages:
    """For the feature that gives the time back."""
    return SqlOutages(session)


def interim_activation(
    uow: UnitOfWork, requirements: ActivationRequirements | None = None
) -> InterimActivationCommands:
    return InterimActivationCommands(
        uow.context,
        SqlActivationRequests(uow.session),
        SqlLocations(uow.session),
        _readiness(uow, requirements),
        InterimActivationFromSettings(SqlSettingValues(uow.session)),
        uow.audit,
        LocationPolicy(),
    )


def location_spaces(uow: UnitOfWork) -> LocationSpaces:
    return LocationSpaces(
        uow.context, SqlLocations(uow.session), SqlTermsOfLocations(uow.session), uow.audit
    )


def location_queries(session: Session) -> LocationQueries:
    return LocationQueries(session, LocationPolicy())


def activation_request_queries(session: Session) -> ActivationRequestQueries:
    return ActivationRequestQueries(session, LocationPolicy())
