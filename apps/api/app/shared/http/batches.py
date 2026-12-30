from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Annotated, Any, TypeVar

from pydantic import Field

from app.shared.outcomes import Refused
from app.shared.uow import UnitOfWork

MAX_EVENTS_PER_BATCH = 100

Event = TypeVar("Event")

EventBatch = Annotated[
    list[Event],
    Field(
        min_length=1,
        max_length=MAX_EVENTS_PER_BATCH,
        description="In the order they happened. Split a longer queue, or one over the body limit.",
    ),
]
"""The list of events in a batch request. The published contract carries the limit."""


class EventOutcome(str, Enum):
    APPLIED = "applied"
    REFUSED = "refused"
    QUARANTINED = "quarantined"


@dataclass(frozen=True)
class EventResult:
    """What became of one event. All three are final: the sender may drop its copy."""

    outcome: EventOutcome
    value: Any = None
    code: str | None = None


Apply = Callable[[UnitOfWork, Event], Any]
Quarantine = Callable[[UnitOfWork, Event, str], object]


def outcome_of(value: Any) -> EventResult:
    if isinstance(value, Refused):
        return EventResult(EventOutcome.REFUSED, code=value.error.code)
    return EventResult(EventOutcome.APPLIED, value=value)
