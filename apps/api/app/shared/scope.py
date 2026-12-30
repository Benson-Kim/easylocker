from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Scope:
    """Which records an actor may reach. Policies decide it and repositories require it."""

    organisation_id: UUID | None
    everything: bool = False

    def __post_init__(self) -> None:
        if self.everything == (self.organisation_id is not None):
            raise ValueError("a scope is either one organisation or everything")

    @classmethod
    def organisation(cls, organisation_id: UUID) -> "Scope":
        return cls(organisation_id)

    @classmethod
    def all_organisations(cls) -> "Scope":
        return cls(None, everything=True)

    def covers(self, organisation_id: UUID) -> bool:
        return self.everything or self.organisation_id == organisation_id
