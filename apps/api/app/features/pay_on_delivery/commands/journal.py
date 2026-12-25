from app.features.pay_on_delivery.domain.record import CodRecord
from app.shared.ports import AuditRecord, AuditTrail, Subject


def note(audit: AuditTrail, action: str, record: CodRecord, **more: object) -> None:
    """The payee and what a person typed stay on the record."""
    audit.record(
        AuditRecord(
            f"pay_on_delivery.{action}",
            Subject("pay_on_delivery", record.parcel_id),
            record.snapshot() | more,
            version=record.version,
        )
    )
