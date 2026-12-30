from sqlalchemy.orm import Session

from app.features.settings.adapters import SqlSettingChanges
from app.features.settings.commands import SettingCommands
from app.features.settings.policy import SettingsPolicy
from app.features.settings.queries import SettingQueries
from app.shared.uow import UnitOfWork


def setting_commands(uow: UnitOfWork) -> SettingCommands:
    return SettingCommands(uow.context, SqlSettingChanges(uow.session), uow.audit, SettingsPolicy())


def setting_queries(session: Session) -> SettingQueries:
    return SettingQueries(session, SettingsPolicy())
