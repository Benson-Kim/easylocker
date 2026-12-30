from enum import Enum

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

REQUIRED_REVISION = 17


class SchemaState(Enum):
    READY = "ready"
    BEHIND = "behind"
    UNREACHABLE = "unreachable"


def schema_state(engine: Engine) -> SchemaState:
    try:
        with engine.connect() as connection:
            if connection.scalar(text("SELECT to_regclass('alembic_version')")) is None:
                return SchemaState.BEHIND
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
    except SQLAlchemyError:
        return SchemaState.UNREACHABLE
    if not str(revision).isdecimal() or int(revision) < REQUIRED_REVISION:
        return SchemaState.BEHIND
    return SchemaState.READY
