from uuid import UUID

from app.features.pay_on_delivery.commands.journal import note
from app.features.pay_on_delivery.domain.payee import Payee
from app.features.pay_on_delivery.domain.record import CodRecord
from app.features.pay_on_delivery.ports import CodRecords
from app.shared.money import Money
from app.shared.ports import AuditTrail
from app.shared.request_context import RequestContext


class Expecting:
    """Writes down what is owed for a parcel, in the transaction that stores the parcel. The
    caller has been authorised for the booking."""

    def __init__(self, context: RequestContext, records: CodRecords, audit: AuditTrail) -> None:
        self._context = context
        self._records = records
        self._audit = audit

    def expect(
        self, parcel_id: UUID, seller_id: UUID, expected: Money, payee: Payee | None
    ) -> None:
        record = CodRecord.expect(parcel_id, seller_id, expected, payee, self._context.now())
        self._records.add(record)
        note(self._audit, "expected", record)
