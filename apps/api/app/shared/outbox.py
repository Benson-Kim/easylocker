from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, Identity, Index, Text, UniqueConstraint, insert, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.shared.database import Base, Identified, Updated, one_of
from app.shared.ports import Subject, Topic
from app.shared.request_context import ActorKind, RequestContext
from app.shared.sensitive import refuse_sensitive

UNFINISHED = text("done_at IS NULL")
DELIVERABLE = text("done_at IS NULL AND NOT dead")


class OutboxRow(Identified, Updated, Base):
    """One event for one consumer. Finished rows have done_at; a skipped dead row has both."""

    __tablename__ = "outbox"
    __table_args__ = (
        UniqueConstraint("event_id", "consumer"),
        one_of("actor_kind", *(kind.value for kind in ActorKind), name="actor_kind"),
        Index(None, "lane", "available_at", "position", postgresql_where=DELIVERABLE),
        Index(
            None, "consumer", "subject_kind", "subject_id", "position", postgresql_where=UNFINISHED
        ),
        Index(None, "request_id"),
    )

    event_id: Mapped[UUID]
    position: Mapped[int] = mapped_column(BigInteger, Identity(always=True))
    topic: Mapped[str] = mapped_column(Text)
    consumer: Mapped[str] = mapped_column(Text)
    lane: Mapped[str] = mapped_column(Text)
    subject_kind: Mapped[str | None] = mapped_column(Text)
    subject_id: Mapped[UUID | None]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    request_id: Mapped[str] = mapped_column(Text)
    actor_kind: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[UUID | None]
    provider_name: Mapped[str | None] = mapped_column(Text)
    on_behalf_of: Mapped[UUID | None]
    organisation_id: Mapped[UUID | None]
    due_since: Mapped[datetime]
    available_at: Mapped[datetime]
    attempts: Mapped[int]
    window_attempts: Mapped[int]
    lost_claims: Mapped[int]
    claim_id: Mapped[UUID | None]
    claimed_until: Mapped[datetime | None]
    done_at: Mapped[datetime | None]
    dead: Mapped[bool]
    last_error: Mapped[str | None] = mapped_column(Text)


class Route(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def lane(self) -> str: ...

    @property
    def ordered(self) -> bool: ...


class Routes(Protocol):
    def for_topic(self, topic: str) -> Sequence[Route]: ...


class UnroutableEvent(Exception):
    """A programming error: the event has no consumer, or lacks what a consumer needs."""


class SqlOutbox:
    def __init__(self, session: Session, context: RequestContext, routes: Routes) -> None:
        self._session = session
        self._context = context
        self._routes = routes

    def enqueue(
        self,
        topic: Topic,
        payload: Mapping[str, Any],
        *,
        subject: Subject | None = None,
        available_at: datetime | None = None,
    ) -> None:
        refuse_sensitive(payload, f"the payload of {topic.name}")
        routes = self._routes.for_topic(topic.name)
        if not routes:
            raise UnroutableEvent(f"nothing consumes {topic.name}")
        now = self._context.now()
        actor = self._context.actor
        event_id = uuid4()
        for route in routes:
            if route.ordered and subject is None:
                raise UnroutableEvent(f"{route.name} is ordered, so {topic.name} needs a subject")
            if route.ordered and available_at is not None:
                raise UnroutableEvent(
                    f"{route.name} is ordered, so {topic.name} cannot be delayed: it would hold"
                    " back later events. Give it a topic of its own with an unordered consumer"
                )
            self._session.execute(
                insert(OutboxRow).values(
                    id=uuid4(),
                    event_id=event_id,
                    topic=topic.name,
                    consumer=route.name,
                    lane=route.lane,
                    subject_kind=subject.kind if subject else None,
                    subject_id=subject.id if subject else None,
                    payload=dict(payload),
                    request_id=self._context.request_id,
                    actor_kind=actor.kind.value,
                    actor_id=actor.id,
                    provider_name=actor.provider_name,
                    on_behalf_of=actor.on_behalf_of,
                    organisation_id=actor.organisation_id,
                    due_since=available_at or now,
                    available_at=available_at or now,
                    attempts=0,
                    window_attempts=0,
                    lost_claims=0,
                    dead=False,
                    created_at=now,
                    updated_at=now,
                )
            )
