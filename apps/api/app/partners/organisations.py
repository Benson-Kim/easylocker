from collections.abc import Collection, Mapping
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.approvals.commands import ApprovalKind
from app.features.approvals.wiring import approvals_in_use
from app.features.custody.ports import Evidence
from app.features.identity.queries import (
    all_hold,
    organisation_names,
    organisation_status,
    seller_standing,
)
from app.features.parcels.ports import RiderCard
from app.shared.access import Permission
from app.shared.errors import Conflict
from app.shared.uow import UnitOfWork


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


class ApprovedCustody:
    """Never takes a device's word for who approved. A device of an earlier release names two
    people, and counts only when those two approved."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session
        self._approvals = approvals_in_use(uow)

    def spend(
        self, parcel_id: UUID, operator_id: UUID, evidence: Evidence
    ) -> tuple[UUID, UUID] | None:
        kind = ApprovalKind.TAKE_CUSTODY
        named = frozenset(UUID(person) for person in evidence.approver_ids)
        try:
            people = (
                self._approvals.use(UUID(evidence.approval_id), kind, parcel_id)
                if evidence.approval_id
                else self._approvals.use_given_by(named, kind, parcel_id)
            )
        except Conflict:
            return None
        still = all_hold(self._session, people, operator_id, Permission.CUSTODY_TAKE)
        return people if still else None
