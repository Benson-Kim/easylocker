from dataclasses import dataclass
from datetime import datetime, timedelta

from app.features.identity.domain.membership import MemberStatus
from app.features.identity.tables import MemberRow


@dataclass(frozen=True)
class Invitations:
    """How long one can be accepted, counted from when it was last given."""

    valid_for: timedelta
    now: datetime

    def end_of(self, member: MemberRow) -> datetime | None:
        if member.status != MemberStatus.INVITED.value:
            return None
        return member.updated_at + self.valid_for

    @property
    def given_after(self) -> datetime:
        """One given at this moment or before has ended."""
        return self.now - self.valid_for
