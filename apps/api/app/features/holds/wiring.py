from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.holds.adapters import HoldProgress, SqlHolds, standing_rules
from app.features.holds.commands import HoldCommands
from app.features.holds.domain.hold import HoldScope, HoldStatus
from app.features.holds.events import HOLD_OVERDUE
from app.features.holds.policy import HoldPolicy
from app.features.holds.ports import Labels, SubjectCard, Subjects
from app.features.holds.queries import HoldCard, HoldQueries
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.ports import AuditRecord, Subject
from app.shared.standing import NamesOf, StillHold, nobody_known
from app.shared.uow import Transactions, UnitOfWork

LIFTED = HoldStatus.LIFTED.value

__all__ = [
    "CHASE_HOLDS",
    "LIFTED",
    "HoldPartners",
    "HoldProgress",
    "HoldScope",
    "SubjectCard",
    "hold_commands",
    "hold_queries",
    "show_hold",
]


@dataclass(frozen=True)
class HoldPartners:
    subjects: Callable[[UnitOfWork], Subjects]
    labels: Callable[[Session, datetime], Labels]


def hold_commands(
    uow: UnitOfWork, partners: HoldPartners, still_hold: StillHold = nobody_known
) -> HoldCommands:
    return HoldCommands(
        uow.context,
        SqlHolds(uow.session),
        partners.subjects(uow),
        standing_rules(uow.session, still_hold),
        uow.audit,
        uow.outbox,
        HoldPolicy(),
    )


def hold_queries(
    session: Session, partners: HoldPartners, names_of: NamesOf, now: datetime
) -> HoldQueries:
    return HoldQueries(session, HoldPolicy(), names_of, partners.labels(session, now))


def show_hold(
    uow: UnitOfWork, partners: HoldPartners, names_of: NamesOf, hold_id: UUID
) -> HoldCard:
    """What was typed about it and who took the goods are read only with a record of who did."""
    queries = hold_queries(uow.session, partners, names_of, uow.context.now())
    found = queries.one(uow.context.actor, hold_id)
    uow.audit.record(AuditRecord("hold.read", Subject("hold", hold_id), {}))
    return found


def chase_holds(transactions: Transactions, clock: Clock) -> int:
    with transactions.begin(job_context(clock)) as uow:
        due = HoldProgress(uow.session).overdue(uow.context.now())
        for hold_id in due:
            uow.outbox.enqueue(HOLD_OVERDUE, {}, subject=Subject("hold", hold_id))
    return len(due)


CHASE_HOLDS = Job("holds.chase", chase_holds)
