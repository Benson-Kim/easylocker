from collections.abc import Callable
from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import Objections, ParcelRepository, PlannedReturn
from app.shared.errors import Conflict
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class SellerDidNotAsk:
    """Our staff sent a parcel back and wrote that its seller asked for it. The seller says that
    nobody of theirs did."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        parcels: ParcelRepository,
        planned: Callable[[UUID], PlannedReturn | None],
        objections: Objections,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._planned = planned
        self._objections = objections
        self._audit = audit

    def permit(self, parcel_id: UUID) -> None:
        scope = self._policy.request_return(self._context.actor)
        if not self._parcels.is_owned(scope, parcel_id):
            raise refusals.parcel_not_found()
        if scope.organisation_id is None:
            raise Conflict("Only the seller can say whether they asked.", code="only_the_seller")

    def handle(self, parcel_id: UUID) -> None:
        self.permit(parcel_id)
        planned = self._planned(parcel_id)
        if planned is None or planned.staff_reason != "SELLER_ASKED":
            raise Conflict(
                "Nobody wrote down that you asked for this parcel back.", code="nobody_said_so"
            )
        self._objections.did_not_ask(parcel_id, planned.leg_id, planned.by)
        subject = Subject("parcel", parcel_id)
        self._audit.record(AuditRecord("parcel.return_not_asked", subject, {}))
