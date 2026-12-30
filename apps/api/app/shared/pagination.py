import binascii
import json
from base64 import urlsafe_b64decode, urlsafe_b64encode
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Generic, Protocol, TypeVar
from uuid import UUID

from sqlalchemy import Select, SQLColumnExpression, literal, tuple_
from sqlalchemy.orm import Session

from app.shared.errors import ValidationFailed

DEFAULT_LIMIT = 25
MAX_LIMIT = 100
MAX_CURSOR_LENGTH = 200


class Dated(Protocol):
    @property
    def id(self) -> Any: ...

    @property
    def created_at(self) -> Any: ...


Row = TypeVar("Row", bound=Dated)


@dataclass(frozen=True)
class Cursor:
    created_at: datetime
    row_id: UUID

    def encode(self) -> str:
        raw = json.dumps([self.created_at.isoformat(), str(self.row_id)])
        return urlsafe_b64encode(raw.encode()).decode().rstrip("=")

    @classmethod
    def decode(cls, value: str) -> "Cursor":
        try:
            raw = urlsafe_b64decode(value + "=" * (-len(value) % 4))
            created_at, row_id = json.loads(raw)
            cursor = cls(datetime.fromisoformat(created_at), UUID(row_id))
        except (binascii.Error, ValueError, TypeError, AttributeError, RecursionError):
            raise ValidationFailed("This page link is not valid.", code="invalid_cursor") from None
        if cursor.created_at.tzinfo is None:
            raise ValidationFailed("This page link is not valid.", code="invalid_cursor")
        return cursor


@dataclass(frozen=True)
class PageRequest:
    limit: int = DEFAULT_LIMIT
    cursor: str | None = None


@dataclass(frozen=True)
class Page(Generic[Row]):
    items: list[Row]
    next_cursor: str | None


def fetch_page(
    session: Session,
    statement: Select[tuple[Row]],
    request: PageRequest,
    *,
    created_at: SQLColumnExpression[datetime],
    row_id: SQLColumnExpression[UUID],
    oldest_first: bool = False,
    moment_of: Callable[[Row], datetime] = lambda row: row.created_at,
) -> Page[Row]:
    """Newest first, unless asked otherwise. The statement selects one entity that carries
    created_at and id. For another order, `created_at` is the moment to sort by, and `moment_of`
    the same for a row that was read."""
    if request.cursor is not None:
        after = Cursor.decode(request.cursor)
        here = tuple_(created_at, row_id)
        there = tuple_(literal(after.created_at), literal(after.row_id))
        statement = statement.where(here > there if oldest_first else here < there)
    limit = max(1, min(request.limit, MAX_LIMIT))
    order = (created_at, row_id) if oldest_first else (created_at.desc(), row_id.desc())
    rows = list(session.scalars(statement.order_by(*order).limit(limit + 1)))
    visible = rows[:limit]
    more = len(rows) > limit
    next_cursor = Cursor(moment_of(visible[-1]), visible[-1].id).encode() if more else None
    return Page(visible, next_cursor)
