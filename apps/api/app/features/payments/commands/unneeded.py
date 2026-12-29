from uuid import UUID

from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.ports import Cases
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


class Unneeded:
    """Money that came for a parcel which was cancelled by then. It belongs to the seller."""

    def __init__(self, context: RequestContext, cases: Cases, audit: AuditTrail) -> None:
        self._context = context
        self._cases = cases
        self._audit = audit

    def note(self, payment_id: UUID, parcel_id: UUID) -> None:
        reason = FinanceCaseReason.PAID_FOR_NOTHING
        self._cases.open(payment_id, reason, self._context.now())
        facts = {"reason": reason.value, "parcel_id": str(parcel_id)}
        subject = Subject("payment", payment_id)
        self._audit.record(AuditRecord("payment.needs_finance", subject, facts))
