from datetime import datetime
from uuid import UUID

from app.features.pay_on_delivery.commands.journal import note
from app.features.pay_on_delivery.events import SELLER_ASKED
from app.features.pay_on_delivery.ports import (
    ClaimRulesInForce,
    CodRecords,
    PeopleWhoAnswer,
)
from app.shared.ports import AuditTrail, Outbox, Subject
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
        people: PeopleWhoAnswer,
        audit: AuditTrail,
        outbox: Outbox,
    ) -> None:
        self._context = context
        self._records = records
        self._rules = rules
        self._people = people
        self._audit = audit
        self._outbox = outbox

    def paid(self, parcel_id: UUID, event_id: UUID, made_at: datetime) -> bool:
        """Whether it was news. It never releases the parcel. Everybody at the seller who can
        answer hears of it at once, because the recipient stands at the counter."""
        record = self._records.lock(Scope.all_organisations(), parcel_id)
        if record is None:
            return False
        before, now = record.version, self._context.now()
        if not record.claim_paid(event_id, made_at, self._rules.rules_at(now).max_claims, now):
            return False
        people = self._people.of(record.seller_id)
        if not people:
            record.seller_was_not_reached(record.claims, now)
        self._records.save(record, before)
        note(self._audit, "claimed", record, device_event_id=str(event_id))
        for person_id in people:
            self._outbox.enqueue(
                SELLER_ASKED,
                {"claim": record.claims, "person_id": str(person_id)},
                subject=Subject("parcel", parcel_id),
            )
        return True
