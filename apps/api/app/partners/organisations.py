from collections.abc import Collection, Mapping, Sequence
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.approvals.commands import ApprovalKind
from app.features.approvals.wiring import approvals_in_use
from app.features.compliance.queries import (
    licences_of,
    papers_a_rider_lacks,
    today_in_kenya,
)
from app.features.custody.ports import Evidence, NamedHolder
from app.features.devices.queries import has_a_phone_in_use
from app.features.holds.queries import seller_is_on_hold
from app.features.identity.queries import (
    organisation_names,
    organisation_status,
    rides_for,
    seller_standing,
    staff_hold,
)
from app.features.locations.queries import directory
from app.features.parcels.domain.quote import Licensee
from app.features.parcels.ports import RiderCard
from app.features.terms.queries import standing_of
from app.shared.errors import Conflict
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder


class RegisteredSellers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def status(self, organisation_id: UUID) -> str | None:
        """A seller whose parcels are on hold books nothing, and hears no reason."""
        if seller_is_on_hold(self._session, organisation_id):
            return None
        return organisation_status(self._session, organisation_id)

    def is_seller(self, organisation_id: UUID) -> bool:
        return seller_standing(self._session, organisation_id) is not None

    def in_good_standing_since(self, organisation_id: UUID) -> datetime | None:
        found = seller_standing(self._session, organisation_id)
        return found.active_since if found else None

    def terms_standing(
        self, organisation_id: UUID, now: datetime
    ) -> Literal["agreed", "not_agreed", "missing"]:
        return standing_of(self._session, organisation_id, now)


class IdentityParties:
    def __init__(self, session: Session) -> None:
        self._session = session

    def organisation_names(self, organisation_ids: Collection[str]) -> Mapping[str, str]:
        names = organisation_names(self._session, [UUID(item) for item in organisation_ids])
        return {str(organisation_id): name for organisation_id, name in names.items()}

    def riders(self, rider_ids: Collection[str]) -> Mapping[str, RiderCard]:
        """No rider has a profile yet, so none has a name to show."""
        return {}


class RegisteredRiders:
    """Whom a parcel may be given to: a rider with their own papers, of a carrier with a licence.
    That holds for the platform's own riders as well."""

    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def employers_of(self, rider_id: UUID) -> Sequence[str]:
        return [str(organisation) for organisation in rides_for(self._session, rider_id)]

    def licensees(self, organisation_ids: Sequence[str]) -> Mapping[str, Licensee]:
        today = [today_in_kenya(self._now)]
        ids = [UUID(item) for item in organisation_ids]
        found = licences_of(self._session, ids, today)
        return {
            str(organisation_id): Licensee(licence.holder_name, licence.number)
            for organisation_id, licence in found.items()
        }

    def papers_lacking(self, rider_id: UUID) -> Sequence[str]:
        return papers_a_rider_lacks(self._session, rider_id, self._now)

    def can_fetch_codes(self, rider_id: UUID) -> bool:
        return has_a_phone_in_use(self._session, rider_id)


class NoFlaggedRecipients:
    """Nothing records a refused or unpaid delivery yet, so nobody has to pay first."""

    def must_prepay(self, phone: str) -> bool:
        return False


class ApprovedCustody:
    """Never takes a device's word for who approved. A device of an earlier release names two
    people, and counts only when those two approved."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._approvals = approvals_in_use(uow, staff_hold)

    def spend(
        self, parcel_id: UUID, operator_id: UUID, evidence: Evidence
    ) -> tuple[UUID, UUID] | None:
        kind = ApprovalKind.TAKE_CUSTODY
        named = frozenset(UUID(person) for person in evidence.approver_ids)
        try:
            return (
                self._approvals.use(UUID(evidence.approval_id), kind, parcel_id)
                if evidence.approval_id
                else self._approvals.use_given_by(named, kind, parcel_id)
            )
        except Conflict:
            return None


class ApprovedDecisions:
    """What two people of support agreed to about custody."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._approvals = approvals_in_use(uow, staff_hold)

    def accepting(self, exception_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        return self._approvals.use(approval_id, ApprovalKind.ACCEPT_HAND_OVER, exception_id)

    def correcting(self, correction_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        return self._approvals.use(approval_id, ApprovalKind.CORRECT_HOLDER, correction_id)


class RidersAndPlaces:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def exists(self, holder: Holder) -> bool:
        if holder.kind == "RIDER":
            return bool(rides_for(self._session, UUID(holder.id)))
        return bool(directory(self._session, [UUID(holder.id)], self._now))

    def has_a_phone(self, holder: Holder) -> bool:
        return holder.kind != "RIDER" or has_a_phone_in_use(self._session, UUID(holder.id))


class NamesOfHolders:
    """Places and organisations by name. A rider or a recipient is a private person, and support
    reads about them where it is recorded that they did."""

    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def of(self, holders: Collection[Holder]) -> Sequence[NamedHolder]:
        ids: dict[str, list[UUID]] = {"LOCATION": [], "SELLER": [], "OPERATOR": []}
        for holder in holders:
            ids.get(holder.kind, []).append(UUID(holder.id))
        places = {entry.id: entry for entry in directory(self._session, ids["LOCATION"], self._now)}
        names = organisation_names(self._session, ids["SELLER"] + ids["OPERATOR"])
        named = []
        for holder in dict.fromkeys(holders):
            found = UUID(holder.id)
            place = places.get(found) if holder.kind == "LOCATION" else None
            name = place.name if place else names.get(found)
            area = place.area if place else None
            named.append(NamedHolder(holder.kind, holder.id, name, area))
        return named
