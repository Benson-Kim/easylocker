from sqlalchemy import Engine, create_engine

STATEMENT_LIMITS = (
    "-c statement_timeout=5s -c lock_timeout=2s -c idle_in_transaction_session_timeout=15s"
)


def build_engine(url: str, *, pool_size: int = 10, max_overflow: int = 5) -> Engine:
    return create_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=5,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 3, "options": STATEMENT_LIMITS},
    )
