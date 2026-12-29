from sqlalchemy.orm import Session

from app.features.approvals.adapters import SqlApprovals, StandingNow, ValidForFromSettings
from app.features.approvals.commands import ApprovalCommands, ApprovalsInUse
from app.features.approvals.policy import ApprovalPolicy
from app.features.approvals.queries import ApprovalQueries
from app.features.settings.queries import SqlSettingValues
from app.shared.standing import NamesOf, StillHold
from app.shared.uow import UnitOfWork


def approval_commands(uow: UnitOfWork) -> ApprovalCommands:
    return ApprovalCommands(
        uow.context,
        SqlApprovals(uow.session),
        ValidForFromSettings(SqlSettingValues(uow.session)),
        uow.audit,
        ApprovalPolicy(),
    )


def approvals_in_use(uow: UnitOfWork, still_hold: StillHold) -> ApprovalsInUse:
    return ApprovalsInUse(
        uow.context,
        SqlApprovals(uow.session),
        StandingNow(uow.session, still_hold),
        uow.audit,
        ApprovalPolicy(),
    )


def approval_queries(session: Session, names_of: NamesOf) -> ApprovalQueries:
    return ApprovalQueries(session, ApprovalPolicy(), names_of)
