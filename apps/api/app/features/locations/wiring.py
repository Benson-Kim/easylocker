from datetime import timedelta

from sqlalchemy.orm import Session

from app.features.locations.adapters import (
    InterimActivationFromSettings,
    NoticeFromSettings,
    PapersOnFile,
    PermitsOnFile,
    SqlActivationRequests,
    SqlLocations,
    SqlOutages,
    SqlSchedules,
    SqlTermsOfLocations,
    StandingNow,
    terms_to_start,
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
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.standing import StillHold, nobody_known
from app.shared.uow import Transactions, UnitOfWork


def _readiness(uow: UnitOfWork, requirements: ActivationRequirements | None) -> Readiness:
    return Readiness(
        uow.context,
        SqlSchedules(uow.session),
        SqlTermsOfLocations(uow.session),
        requirements or PapersOnFile(uow.session),
    )


def location_commands(
    uow: UnitOfWork,
    requirements: ActivationRequirements | None = None,
    still_hold: StillHold = nobody_known,
) -> LocationCommands:
    return LocationCommands(
        uow.context,
        SqlLocations(uow.session),
        SqlSchedules(uow.session),
        SqlTermsOfLocations(uow.session),
        _readiness(uow, requirements),
        SqlOutages(uow.session),
        NoticeFromSettings(SqlSettingValues(uow.session)),
        StandingNow(uow.session, still_hold),
        uow.audit,
        uow.outbox,
        LocationPolicy(),
    )


def outages(session: Session) -> SqlOutages:
    """For the feature that gives the time back."""
    return SqlOutages(session)


def interim_activation(
    uow: UnitOfWork,
    requirements: ActivationRequirements | None = None,
    still_hold: StillHold = nobody_known,
) -> InterimActivationCommands:
    return InterimActivationCommands(
        uow.context,
        SqlActivationRequests(uow.session),
        SqlLocations(uow.session),
        _readiness(uow, requirements),
        InterimActivationFromSettings(SqlSettingValues(uow.session)),
        StandingNow(uow.session, still_hold),
        uow.audit,
        LocationPolicy(),
    )


AHEAD_OF_US = timedelta(hours=14)
"""The furthest that a local day anywhere is ahead of ours."""


def _start_new_terms(transactions: Transactions, clock: Clock) -> int:
    with transactions.sessions() as session:
        due = terms_to_start(session, (clock.now() + AHEAD_OF_US).date())
    started = 0
    for location_id in due:
        with transactions.begin(job_context(clock)) as uow:
            started += location_commands(uow).start_next_terms(location_id)
    return started


START_NEW_TERMS = Job("locations.start_new_terms", _start_new_terms)


def location_spaces(uow: UnitOfWork) -> LocationSpaces:
    return LocationSpaces(
        uow.context,
        SqlLocations(uow.session),
        SqlTermsOfLocations(uow.session),
        PermitsOnFile(uow.session),
        uow.audit,
    )


def location_queries(session: Session) -> LocationQueries:
    return LocationQueries(session, LocationPolicy())


def activation_request_queries(session: Session) -> ActivationRequestQueries:
    return ActivationRequestQueries(session, LocationPolicy())
