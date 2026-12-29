import traceback
from typing import Any

import psycopg
from sqlalchemy.exc import DBAPIError

from app.shared.redaction import redact_text

MAX_CHAIN = 5
MAX_FRAMES = 30


def database_facts(error: BaseException) -> dict[str, Any]:
    """What a database error is about, without the row values PostgreSQL puts in its message."""
    original = error.orig if isinstance(error, DBAPIError) else error
    facts: dict[str, Any] = {"database_error": type(original).__name__}
    if isinstance(original, psycopg.Error):
        diagnosis = original.diag
        named = {
            "sqlstate": original.sqlstate,
            "table": diagnosis.table_name,
            "column": diagnosis.column_name,
            "constraint": diagnosis.constraint_name,
        }
        facts |= {name: value for name, value in named.items() if value}
    return facts


def describe_failure(error: BaseException) -> str:
    parts: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen and len(parts) < MAX_CHAIN:
        seen.add(id(current))
        frames = "".join(traceback.format_tb(current.__traceback__, limit=-MAX_FRAMES))
        parts.append(f"{_redact_frames(frames)}{_summary(current)}")
        current = current.__cause__ or (
            None if current.__suppress_context__ else current.__context__
        )
    return "\ncaused by:\n".join(parts)


def _redact_frames(frames: str) -> str:
    return "".join(redact_text(line) for line in frames.splitlines(keepends=True))


def _summary(error: BaseException) -> str:
    name = type(error).__name__
    if isinstance(error, DBAPIError | psycopg.Error):
        facts = " ".join(f"{key}={value}" for key, value in database_facts(error).items())
        return f"{name}: {facts}"
    return f"{name}: {redact_text(str(error))}"
