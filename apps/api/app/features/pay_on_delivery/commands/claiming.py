from uuid import UUID

from app.features.pay_on_delivery.commands.journal import note
from app.features.pay_on_delivery.ports import ClaimRulesInForce, CodRecords
from app.shared.ports import AuditTrail
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


class Claiming:
    """What a recipient told whoever holds the parcel. The caller holds the parcel's lock, and
    knows that the device speaks for the holder."""

    def __init__(
        self,
        context: RequestContext,
        records: CodRecords,
        rules: ClaimRulesInForce,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._records = records
        self._rules = rules
        self._audit = audit

    def paid(self, parcel_id: UUID, event_id: UUID) -> bool:
        """Whether it was news. It never releases the parcel."""
        record = self._records.lock(Scope.all_organisations(), parcel_id)
        if record is None:
            return False
        before, now = record.version, self._context.now()
        if not record.claim_paid(event_id, self._rules.rules_at(now).max_claims, now):
            return False
        self._records.save(record, before)
        note(self._audit, "claimed", record, device_event_id=str(event_id))
        return True
