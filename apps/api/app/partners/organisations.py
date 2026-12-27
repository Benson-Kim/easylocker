from collections.abc import Collection, Mapping, Sequence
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
    rides_for,
    seller_standing,
)
from app.features.locations.queries import directory
from app.features.parcels.ports import RiderCard
from app.shared.access import Permission
from app.shared.errors import Conflict
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder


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


class RegisteredRiders:
    """Nobody keeps licences or vetting of riders yet, so only their membership is asked."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def employers_of(self, rider_id: UUID) -> Sequence[str]:
        return [str(organisation) for organisation in rides_for(self._session, rider_id)]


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


class ApprovedDecisions:
    """What two people of support agreed to about custody. Both must still be allowed to."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session
        self._operator_id = uow.context.actor.organisation_id
        self._approvals = approvals_in_use(uow)

    def accepting(self, exception_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        return self._spend(ApprovalKind.ACCEPT_HAND_OVER, exception_id, approval_id)

    def correcting(self, correction_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        return self._spend(ApprovalKind.CORRECT_HOLDER, correction_id, approval_id)

    def _spend(self, kind: ApprovalKind, subject_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        people = self._approvals.use(approval_id, kind, subject_id)
        needed = Permission.CUSTODY_EXCEPTIONS_RESOLVE
        if self._operator_id is None or not all_hold(
            self._session, people, self._operator_id, needed
        ):
            raise Conflict("Two people have not approved this.", code="approval_needed")
        return people


class RidersAndPlaces:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def exists(self, holder: Holder) -> bool:
        if holder.kind == "RIDER":
            return bool(rides_for(self._session, UUID(holder.id)))
        return bool(directory(self._session, [UUID(holder.id)], self._now))
