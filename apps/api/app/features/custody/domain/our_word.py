from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from app.shared.errors import Conflict
from easylocker_rules import Holder


class Said(str, Enum):
    """Where the recipient told us that they never got it."""

    ON_THE_PAGE = "on_the_page"
    BY_CALLING = "by_calling"
    BY_USSD = "by_ussd"


@dataclass
class DeliveredByOurWord:
    """Our staff wrote down that the recipient has a parcel. No code and no device stands for it.
    The recipient is told and can deny it for a while, and until then the parcel is not over for
    good: no claim ends and no money counts as settled."""

    id: UUID
    parcel_id: UUID
    cause_id: UUID
    giver: Holder
    people: frozenset[UUID]
    written_at: datetime
    object_until: datetime
    updated_at: datetime
    version: int = 1
    objected_at: datetime | None = None
    objected: Said | None = None
    undone_at: datetime | None = None

    @classmethod
    def write(
        cls,
        parcel_id: UUID,
        cause_id: UUID,
        giver: Holder,
        people: frozenset[UUID],
        now: datetime,
        object_until: datetime,
    ) -> "DeliveredByOurWord":
        return cls(uuid4(), parcel_id, cause_id, giver, people, now, object_until, now)

    def object(self, how: Said, now: datetime) -> None:
        """Claims may have ended after the time, so from then on somebody has to call, and a
        person hears why it took so long."""
        if self.objected_at is not None:
            raise Conflict("You told us already. Somebody looks at it.", code="already_said")
        if now >= self.object_until and how is not Said.BY_CALLING:
            raise Conflict("The time to say this here is over. Call us.", code="too_late_to_object")
        self.objected_at, self.objected = now, how
        self._touch(now)

    def undo(self, to: Holder, now: datetime) -> None:
        """Two people put it right again. The parcel is where it was before."""
        self.require_undoable(to)
        self.undone_at = now
        self._touch(now)

    def require_undoable(self, to: Holder) -> None:
        if self.objected_at is None or self.undone_at is not None:
            raise Conflict("Nobody says that this is wrong.", code="nobody_objects")
        if to != self.giver:
            raise Conflict(
                "Write down first that it is still where it was before.", code="back_to_the_giver"
            )

    def _touch(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
