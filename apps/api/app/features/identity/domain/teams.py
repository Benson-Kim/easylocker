"""How many people each team needs before we work with real parcels.

When two people wrote something down and somebody says that it is not so, a person who had no part
in it decides. With two people in the team nobody is left, and what they stopped stays stopped."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

from app.features.identity.domain.roles import Role


class Team(str, Enum):
    SUPPORT = "support"
    OPERATIONS = "operations"


ROLE_OF: Mapping[Team, Role] = MappingProxyType(
    {Team.SUPPORT: Role.SUPPORT, Team.OPERATIONS: Role.OPERATIONS}
)
NEEDED = 3


@dataclass(frozen=True)
class TeamSize:
    team: Team
    people: int
    needed: int = NEEDED

    @property
    def is_enough(self) -> bool:
        return self.people >= self.needed
