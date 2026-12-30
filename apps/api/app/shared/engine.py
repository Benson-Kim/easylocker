from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.shared.tenancy import refuse_unscoped

SESSION_SETTINGS = (
    "-c timezone=UTC -c statement_timeout=5s -c lock_timeout=2s "
    "-c idle_in_transaction_session_timeout=15s"
)


def build_engine(url: str, *, pool_size: int = 10, max_overflow: int = 5) -> Engine:
    return create_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=5,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 3, "options": SESSION_SETTINGS},
    )


def build_sessions(engine: Engine) -> sessionmaker[Session]:
    sessions = sessionmaker(engine, expire_on_commit=False)
    event.listen(sessions, "do_orm_execute", refuse_unscoped)
    return sessions
