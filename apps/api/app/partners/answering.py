"""Who answers for a parcel that lies with a rider or at a place, as people and not as a record."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.approvals.commands import ApprovalKind
from app.features.approvals.queries import people_who_agreed
from app.features.identity.queries import (
    staff_of_place,
    staff_of_seller,
    works_at_places_of,
    works_for_sellers,
)
from app.features.identity.wiring import tell_made_answerable
from app.features.locations.queries import directory, places_of
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder


class PeopleWhoAnswer:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._session = uow.session

    def of(self, holder: Holder) -> Collection[UUID]:
        if holder.kind == "RIDER":
            return [UUID(holder.id)]
        if holder.kind == "SELLER":
            return staff_of_seller(self._session, UUID(holder.id))
        if holder.kind != "LOCATION":
            return []
        places = directory(self._session, [UUID(holder.id)], self._uow.context.now())
        return staff_of_place(self._session, [place.organisation_id for place in places])

    def tell(self, holder: Holder) -> None:
        tell_made_answerable(self._uow, self.of(holder))

    def agreed_to(self, correction_id: UUID) -> Collection[UUID]:
        return people_who_agreed(self._session, ApprovalKind.CORRECT_HOLDER, correction_id)


def holders_spoken_for(session: Session, person_id: UUID) -> Sequence[Holder]:
    """Themselves as a rider, and every place and seller where they work."""
    places = places_of(session, works_at_places_of(session, person_id))
    here = [Holder("LOCATION", str(place_id)) for place_id in places]
    sellers = works_for_sellers(session, person_id)
    sold = [Holder("SELLER", str(seller_id)) for seller_id in sellers]
    return [Holder("RIDER", str(person_id)), *here, *sold]
