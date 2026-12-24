from collections.abc import Mapping
from datetime import datetime
from typing import Any

from sqlalchemy import Index, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import Base, Identified, Updated
from app.shared.request_context import RequestContext


class OutboxRow(Identified, Updated, Base):
    __tablename__ = "outbox"
    __table_args__ = (
        Index(None, "available_at", postgresql_where=text("done_at IS NULL AND NOT dead")),
    )

    topic: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    request_id: Mapped[str] = mapped_column(Text)
    available_at: Mapped[datetime]
    attempts: Mapped[int] = mapped_column(default=0)
    claimed_until: Mapped[datetime | None]
    done_at: Mapped[datetime | None]
    dead: Mapped[bool] = mapped_column(default=False)
    last_error: Mapped[str | None] = mapped_column(Text)


class SqlOutbox:
    def __init__(self, session: Session, context: RequestContext) -> None:
        self._session = session
        self._context = context

    def enqueue(
        self, topic: str, payload: Mapping[str, Any], *, available_at: datetime | None = None
    ) -> None:
        now = self._context.now()
        self._session.add(
            OutboxRow(
                topic=topic,
                payload=dict(payload),
                request_id=self._context.request_id,
                available_at=available_at or now,
                created_at=now,
                updated_at=now,
            )
        )
