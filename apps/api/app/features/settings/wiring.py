from sqlalchemy.orm import Session

from app.features.settings.adapters import SqlSettingChanges, SqlSettingRequests, StandingNow
from app.features.settings.commands import SettingCommands, SettingRequestCommands
from app.features.settings.policy import SettingsPolicy
from app.features.settings.queries import (
    SettingQueries,
    SettingRequestQueries,
    SqlSettingValues,
)
from app.shared.standing import NamesOf, StillHold, nobody_known
from app.shared.uow import UnitOfWork


def setting_commands(uow: UnitOfWork) -> SettingCommands:
    return SettingCommands(uow.context, SqlSettingChanges(uow.session), uow.audit, SettingsPolicy())


def setting_requests(
    uow: UnitOfWork, still_hold: StillHold = nobody_known
) -> SettingRequestCommands:
    return SettingRequestCommands(
        uow.context,
        SqlSettingRequests(uow.session),
        SqlSettingChanges(uow.session),
        setting_commands(uow),
        SqlSettingValues(uow.session),
        StandingNow(uow.session, still_hold),
        uow.audit,
        SettingsPolicy(),
    )


def setting_request_queries(session: Session, names_of: NamesOf) -> SettingRequestQueries:
    return SettingRequestQueries(session, SettingsPolicy(), names_of)


def setting_queries(session: Session) -> SettingQueries:
    return SettingQueries(session, SettingsPolicy())
