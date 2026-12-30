from collections.abc import Callable, Collection
from uuid import UUID

from app.shared.errors import Forbidden
from app.shared.ports import Subject


class Uninvolved:
    """Nobody decides about their own parcel, neither alone nor as one of two."""

    def __init__(self, is_own: Callable[[Subject, Collection[UUID]], bool]) -> None:
        self._is_own = is_own

    def require(self, subject: Subject, *people: UUID | None) -> None:
        if self._is_own(subject, [person for person in people if person is not None]):
            raise own_parcel()


def own_parcel() -> Forbidden:
    return Forbidden("Somebody else has to decide about this parcel.", code="own_parcel")
