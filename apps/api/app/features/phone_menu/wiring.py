from datetime import timedelta

from app.features.phone_menu.adapters import SqlMenuSessions
from app.features.phone_menu.domain.session import MenuSession
from app.features.phone_menu.ports import MenuSessions
from app.shared.clock import Clock
from app.shared.jobs import Job, job_context
from app.shared.uow import Transactions, UnitOfWork

__all__ = ["FORGET_MENU_SESSIONS", "MenuSession", "MenuSessions", "menu_sessions"]

KEPT_FOR = timedelta(days=3)
"""Long enough to look into a complaint. After that nobody needs to know who called when."""
FORGOTTEN_AT_ONCE = 1000


def menu_sessions(uow: UnitOfWork) -> MenuSessions:
    return SqlMenuSessions(uow.session)


def forget_sessions(transactions: Transactions, clock: Clock) -> int:
    with transactions.begin(job_context(clock)) as uow:
        return menu_sessions(uow).forget(clock.now() - KEPT_FOR, FORGOTTEN_AT_ONCE)


FORGET_MENU_SESSIONS = Job("phone_menu.forget_sessions", forget_sessions)
