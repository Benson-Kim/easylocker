from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import UUID


class NoteKind(str, Enum):
    HANDED_OVER = "handed_over"
    PUT_DOWN = "put_down"
    SAID = "said"
    """What somebody told us on the phone."""


@dataclass(frozen=True)
class TaskNote:
    """What the next one has to know. It is never changed."""

    id: UUID
    exception_id: UUID
    kind: NoteKind
    text: str = field(repr=False)
    written_by: UUID
    to_person: UUID | None
    created_at: datetime
