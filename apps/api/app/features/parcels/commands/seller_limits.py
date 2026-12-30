from dataclasses import dataclass, field
from uuid import UUID

from app.features.parcels.commands import refusals
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.ports import LimitChanges, NewLimits, SellerRecords
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class ChangeSellerLimits:
    """version is 0 while the seller has the limits everyone starts with."""

    seller_id: UUID
    version: int
    limits: NewLimits
    reason: str = field(repr=False)


class SellerLimitsHandler:
    """A person decides. Whether the seller has earned it is shown to them and written down, and
    stops nothing."""

    def __init__(
        self,
        context: RequestContext,
        policy: ParcelPolicy,
        records: SellerRecords,
        changes: LimitChanges,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._policy = policy
        self._records = records
        self._changes = changes
        self._audit = audit

    def permit(self) -> None:
        self._policy.manage_seller_limits(self._context.actor)

    def change(self, command: ChangeSellerLimits) -> None:
        self.permit()
        record = self._records.of(command.seller_id)
        if record is None:
            raise refusals.seller_not_found()
        version = self._changes.change(
            command.seller_id, command.version, command.limits, command.reason
        )
        self._audit.record(
            AuditRecord(
                "seller_limits.changed",
                Subject("seller_limits", command.seller_id),
                {
                    "parcels_per_day": command.limits.parcels_per_day,
                    "max_declared_value": str(command.limits.max_declared_value),
                    "had_earned_it": record.may_have_limits_raised(self._context.now()),
                    "delivered_parcels": record.delivered_parcels,
                },
                version=version,
            )
        )
