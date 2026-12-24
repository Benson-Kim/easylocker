from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID

from app.shared.clock import Clock


class ActorKind(str, Enum):
    PERSON = "person"
    DEVICE = "device"
    PROVIDER = "provider"
    SYSTEM = "system"
    ANONYMOUS = "anonymous"


@dataclass(frozen=True)
class Actor:
    """Who is acting. Use the constructors below, which keep each kind's identity complete."""

    kind: ActorKind
    id: UUID | None = None
    organisation_id: UUID | None = None
    on_behalf_of: UUID | None = None

    def __post_init__(self) -> None:
        identified = self.kind in {ActorKind.PERSON, ActorKind.DEVICE}
        if identified and self.id is None:
            raise ValueError(f"a {self.kind.value} actor needs an id")
        if self.kind is ActorKind.ANONYMOUS and (self.id or self.organisation_id):
            raise ValueError("an anonymous actor has no identity")

    @classmethod
    def person(
        cls, user_id: UUID, organisation_id: UUID | None, *, on_behalf_of: UUID | None = None
    ) -> "Actor":
        return cls(ActorKind.PERSON, user_id, organisation_id, on_behalf_of)

    @classmethod
    def device(cls, device_id: UUID, organisation_id: UUID | None) -> "Actor":
        return cls(ActorKind.DEVICE, device_id, organisation_id)

    @classmethod
    def provider(cls) -> "Actor":
        return cls(ActorKind.PROVIDER)

    @classmethod
    def system(cls, organisation_id: UUID | None = None) -> "Actor":
        return cls(ActorKind.SYSTEM, None, organisation_id)

    @classmethod
    def anonymous(cls) -> "Actor":
        return cls(ActorKind.ANONYMOUS)


@dataclass(frozen=True)
class RequestContext:
    actor: Actor
    request_id: str
    clock: Clock

    def now(self) -> datetime:
        return self.clock.now()
