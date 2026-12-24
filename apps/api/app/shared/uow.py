from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from app.shared.audit import SqlAuditTrail
from app.shared.outbox import Routes, SqlOutbox
from app.shared.request_context import RequestContext


class UnitOfWork:
    """One transaction: state, audit entries and outbox rows commit together or not at all."""

    def __init__(self, session: Session, context: RequestContext, routes: Routes) -> None:
        self.session = session
        self.context = context
        self.audit = SqlAuditTrail(session, context)
        self.outbox = SqlOutbox(session, context, routes)


@dataclass(frozen=True)
class Transactions:
    sessions: sessionmaker[Session]
    routes: Routes

    @contextmanager
    def begin(self, context: RequestContext) -> Iterator[UnitOfWork]:
        with self.sessions.begin() as session:
            yield UnitOfWork(session, context, self.routes)
