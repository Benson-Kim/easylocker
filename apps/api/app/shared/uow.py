from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session, sessionmaker

from app.shared.audit import SqlAuditTrail
from app.shared.outbox import SqlOutbox
from app.shared.request_context import RequestContext


class UnitOfWork:
    """One transaction: state, audit entries and outbox rows commit together or not at all."""

    def __init__(self, session: Session, context: RequestContext) -> None:
        self.session = session
        self.context = context
        self.audit = SqlAuditTrail(session, context)
        self.outbox = SqlOutbox(session, context)


@contextmanager
def unit_of_work(sessions: sessionmaker[Session], context: RequestContext) -> Iterator[UnitOfWork]:
    with sessions.begin() as session:
        yield UnitOfWork(session, context)
