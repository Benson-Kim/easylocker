from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.shared.clock import Clock


@dataclass(frozen=True)
class Actor:
    user_id: UUID
    organisation_id: UUID


@dataclass(frozen=True)
class RequestContext:
    actor: Actor
    request_id: str
    clock: Clock

    def now(self) -> datetime:
        return self.clock.now()
