from uuid import UUID

from app.features.pay_on_delivery.domain.record import Channel
from app.features.pay_on_delivery.ports import CodRecords, PaidParcels
from app.shared.request_context import RequestContext
from app.shared.scope import Scope


class Asking:
    """Writes down whether the seller was really told, so that nobody says so before it is true. It
    is a note beside the record: the version stays."""

    def __init__(self, context: RequestContext, parcels: PaidParcels, records: CodRecords) -> None:
        self._context = context
        self._parcels = parcels
        self._records = records

    def told(self, parcel_id: UUID, claim: int, channel: Channel) -> None:
        self._parcels.lock(parcel_id)
        record = self._records.lock(Scope.all_organisations(), parcel_id)
        if record and record.seller_was_asked(claim, channel, self._context.now()):
            self._records.save_steps(record)

    def not_reached(self, parcel_id: UUID, claim: int) -> None:
        self._parcels.lock(parcel_id)
        record = self._records.lock(Scope.all_organisations(), parcel_id)
        if record and record.seller_was_not_reached(claim, self._context.now()):
            self._records.save_steps(record)
