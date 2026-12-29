from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace

from sqlalchemy.orm import Session, sessionmaker

from app.shared.audit import SqlAuditTrail
from app.shared.outbox import Routes, SqlOutbox
from app.shared.request_context import Actor, RequestContext

_open: ContextVar[bool] = ContextVar("unit_of_work_open", default=False)


class NestedUnitOfWork(Exception):
    """A programming error: the inner one would commit even if the outer one rolled back."""


class UnitOfWork:
    """One transaction: state, audit entries and outbox rows commit together or not at all."""

    def __init__(self, session: Session, context: RequestContext, routes: Routes) -> None:
        self.session = session
        self.context = context
        self._routes = routes
        self.audit = SqlAuditTrail(session, context)
        self.outbox = SqlOutbox(session, context, routes)

    def acting_as(self, actor: Actor) -> "UnitOfWork":
        """The same transaction, for the person that a channel has found out about."""
        return UnitOfWork(self.session, replace(self.context, actor=actor), self._routes)


@dataclass(frozen=True)
class Transactions:
    sessions: sessionmaker[Session]
    routes: Routes

    @contextmanager
    def begin(self, context: RequestContext) -> Iterator[UnitOfWork]:
        if _open.get():
            raise NestedUnitOfWork("pass the open unit of work on instead of beginning another")
        token = _open.set(True)
        try:
            with self.sessions.begin() as session:
                yield UnitOfWork(session, context, self.routes)
        finally:
            _open.reset(token)
