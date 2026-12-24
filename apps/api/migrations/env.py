from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from app.shared.models import metadata
from app.shared.settings import MigrationSettings

SESSION_LIMITS = "-c lock_timeout=5s -c statement_timeout=300s"

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def database_url() -> str:
    supplied = context.config.attributes.get("database_url")
    return str(supplied or MigrationSettings().migration_database_url)


def run_offline() -> None:
    context.configure(url=database_url(), target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    engine = create_engine(
        database_url(),
        poolclass=NullPool,
        connect_args={"connect_timeout": 5, "options": SESSION_LIMITS},
    )
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
