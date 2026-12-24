import binascii
import json
from base64 import urlsafe_b64decode, urlsafe_b64encode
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
) -> Page[Row]:
    """Newest first. The statement selects one entity that carries created_at and id."""
    if request.cursor is not None:
        after = Cursor.decode(request.cursor)
        statement = statement.where(
            tuple_(created_at, row_id) < tuple_(literal(after.created_at), literal(after.row_id))
        )
    limit = max(1, min(request.limit, MAX_LIMIT))
    ordered = statement.order_by(created_at.desc(), row_id.desc()).limit(limit + 1)
    rows = list(session.scalars(ordered))
    visible = rows[:limit]
    more = len(rows) > limit
    next_cursor = Cursor(visible[-1].created_at, visible[-1].id).encode() if more else None
    return Page(visible, next_cursor)
