from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.features.compliance.adapters import KeepersNow, SqlPapers
from app.features.compliance.commands import PaperCommands
from app.features.compliance.domain.kinds import SubjectKind
from app.features.compliance.domain.paper import Subject
from app.features.compliance.policy import CompliancePolicy
from app.features.compliance.ports import Subjects
from app.features.compliance.queries import PaperQueries, today_in_kenya
from app.shared.ports import AuditRecord
from app.shared.ports import Subject as AuditSubject
from app.shared.request_context import RequestContext
from app.shared.standing import StillHold, nobody_known
from app.shared.uow import UnitOfWork

__all__ = [
    "PaperPartners",
    "Subject",
    "SubjectKind",
    "paper_commands",
    "paper_queries",
    "record_reading",
]


@dataclass(frozen=True)
class PaperPartners:
    subjects: Callable[[Session], Subjects]


class KenyanCalendar:
    def __init__(self, context: RequestContext) -> None:
        self._context = context

    def today(self) -> date:
        return today_in_kenya(self._context.now())


def paper_commands(
    uow: UnitOfWork, partners: PaperPartners, still_hold: StillHold = nobody_known
) -> PaperCommands:
    return PaperCommands(
        uow.context,
        SqlPapers(uow.session),
        partners.subjects(uow.session),
        KeepersNow(uow.session, still_hold),
        KenyanCalendar(uow.context),
        uow.audit,
        CompliancePolicy(),
    )


def paper_queries(session: Session) -> PaperQueries:
    return PaperQueries(session, CompliancePolicy())


def record_reading(uow: UnitOfWork, paper_id: object, about: AuditSubject) -> None:
    """A person's paper was read in full."""
    uow.audit.record(AuditRecord("compliance.paper_read", about, {"paper_id": str(paper_id)}))
