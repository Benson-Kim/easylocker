from collections.abc import Collection, Mapping
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.identity.queries import (
    are_active_members,
    organisation_names,
    organisation_status,
    seller_standing,
)
from app.features.parcels.ports import RiderCard


class RegisteredSellers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def status(self, organisation_id: UUID) -> str | None:
        return organisation_status(self._session, organisation_id)

    def is_seller(self, organisation_id: UUID) -> bool:
        return seller_standing(self._session, organisation_id) is not None

    def in_good_standing_since(self, organisation_id: UUID) -> datetime | None:
        found = seller_standing(self._session, organisation_id)
        return found.active_since if found else None


class IdentityParties:
    def __init__(self, session: Session) -> None:
        self._session = session

    def organisation_names(self, organisation_ids: Collection[str]) -> Mapping[str, str]:
        names = organisation_names(self._session, [UUID(item) for item in organisation_ids])
        return {str(organisation_id): name for organisation_id, name in names.items()}

    def riders(self, rider_ids: Collection[str]) -> Mapping[str, RiderCard]:
        """No rider has a profile yet, so none has a name to show."""
        return {}


class NoFlaggedRecipients:
    """Nothing records a refused or unpaid delivery yet, so nobody has to pay first."""

    def must_prepay(self, phone: str) -> bool:
        return False


class StaffApprovers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def are_staff(self, person_ids: tuple[str, ...], organisation_id: str) -> bool:
        people = {UUID(person) for person in person_ids}
        return are_active_members(self._session, people, UUID(organisation_id))
