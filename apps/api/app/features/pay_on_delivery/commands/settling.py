from dataclasses import dataclass, field
from uuid import UUID

from app.features.pay_on_delivery.commands.journal import note
from app.features.pay_on_delivery.domain.record import Settlement
from app.features.pay_on_delivery.policy import PayOnDeliveryPolicy
from app.features.pay_on_delivery.ports import CodRecords, PaidParcels
from app.shared.errors import Forbidden, NotFound
from app.shared.ports import AuditTrail, Subject
from app.shared.request_context import ActorKind, RequestContext
from app.shared.scope import Scope
from app.shared.uninvolved import Uninvolved


@dataclass(frozen=True)
class Settle:
    parcel_id: UUID
    version: int
    how: Settlement
    note: str = field(repr=False)


class Settling:
    """Support asked the seller and the recipient, and writes down how their money was settled.
    Nothing here moves it."""

    def __init__(
        self,
        context: RequestContext,
        policy: PayOnDeliveryPolicy,
        parcels: PaidParcels,
        records: CodRecords,
        audit: AuditTrail,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._parcels = parcels
        self._records = records
        self._audit = audit
        self._uninvolved = uninvolved

    def permit(self) -> None:
        self._policy.settle(self._context.actor)

    def settle(self, command: Settle) -> None:
        self.permit()
        actor, now = self._context.actor, self._context.now()
        if actor.kind is not ActorKind.PERSON or actor.id is None:
            raise Forbidden("Only a person can close this.")
        parcel = self._parcels.lock(command.parcel_id)
        record = self._records.lock(Scope.all_organisations(), command.parcel_id)
        if parcel is None or record is None:
            raise NotFound("No payment is expected for this parcel.")
        self._uninvolved.require(Subject("parcel", command.parcel_id), actor.id)
        record.require_version(command.version)
        if parcel.ended_without_delivery:
            record.open_settlement(now)
        record.settle(command.how, command.note, actor.id, now)
        self._records.save(record, command.version)
        note(self._audit, "settled", record)
