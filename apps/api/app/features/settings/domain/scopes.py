from dataclasses import dataclass
from enum import Enum
from uuid import UUID


class ScopeKind(str, Enum):
    PLATFORM = "platform"
    ORGANISATION = "organisation"
    LOCATION = "location"


@dataclass(frozen=True)
class SettingScope:
    kind: ScopeKind
    id: UUID | None = None

    def __post_init__(self) -> None:
        if (self.kind is ScopeKind.PLATFORM) != (self.id is None):
            raise ValueError("every scope but the platform names what it applies to")


PLATFORM = SettingScope(ScopeKind.PLATFORM)


@dataclass(frozen=True)
class Placement:
    """What a value is wanted for. Naming the organisation and the location lets either override
    the platform's value; the location is the narrower one."""

    organisation_id: UUID | None = None
    location_id: UUID | None = None

    def narrowest_first(self) -> tuple[SettingScope, ...]:
        named = (
            (ScopeKind.LOCATION, self.location_id),
            (ScopeKind.ORGANISATION, self.organisation_id),
        )
        return (*(SettingScope(kind, found) for kind, found in named if found), PLATFORM)


EVERYWHERE = Placement()
