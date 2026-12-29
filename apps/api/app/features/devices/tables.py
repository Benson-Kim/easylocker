from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.features.devices.domain import (
    Device,
    DeviceKey,
    DeviceKind,
    DeviceStatus,
    KeyProtection,
    LogPosition,
    Owner,
    Replacement,
    Revocation,
    RevocationReason,
    Suspension,
    SuspensionReason,
)
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import OrganisationOwned
from app.shared.versioning import Versioned
from easylocker_rules import PublicKey


class DeviceRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """claimed_protection is the device's own word. verified_protection stays empty until an
    attestation is checked here."""

    __tablename__ = "device"
    __table_args__ = (
        UniqueConstraint("key_fingerprint"),
        one_of("kind", *(kind.value for kind in DeviceKind), name="kind"),
        one_of("status", *(status.value for status in DeviceStatus), name="status"),
        one_of("algorithm", "ed25519", "p256", name="algorithm"),
        one_of("claimed_protection", *(item.value for item in KeyProtection), name="claimed"),
        one_of("verified_protection", *(item.value for item in KeyProtection), name="verified"),
        one_of("revocation_reason", *(item.value for item in RevocationReason), name="reason"),
        one_of("suspension_reason", *(item.value for item in SuspensionReason), name="on_hold"),
        CheckConstraint("num_nonnulls(user_id, location_id) = 1", name="owner"),
        CheckConstraint(
            "octet_length(public_key) = CASE algorithm WHEN 'ed25519' THEN 32 ELSE 65 END",
            name="key_length",
        ),
        CheckConstraint("key_fingerprint = sha256(public_key)", name="fingerprint"),
        CheckConstraint(
            "(status = 'revoked') = (revoked_at IS NOT NULL)"
            " AND num_nulls(revoked_at, revocation_reason, revoked_at_sequence) IN (0, 3)",
            name="revocation",
        ),
        CheckConstraint(
            "0 <= judged_through AND judged_through <= acknowledged_through"
            " AND last_sequence >= 0 AND revoked_at_sequence <= last_sequence",
            name="log",
        ),
        CheckConstraint(
            "approved_by <> registered_by AND approved_by <> user_id", name="second_person"
        ),
        CheckConstraint(
            "replaces_device_id IS NULL OR status IN ('registered', 'revoked')"
            " OR approved_by IS NOT NULL",
            name="approved_replacement",
        ),
        CheckConstraint("battery_pct BETWEEN 0 AND 100", name="battery"),
        Index(None, "organisation_id", "created_at", "id"),
        Index(None, "created_at", "id"),
        Index(None, "user_id"),
        Index(None, "location_id"),
        Index(None, "last_contact_at"),
        Index(
            "ix_device_unjudged",
            "id",
            postgresql_where=text("judged_through < acknowledged_through"),
        ),
        Index(
            "ix_device_waiting_behind_gap",
            "id",
            postgresql_where=text("acknowledged_through < last_sequence"),
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    kind: Mapped[str] = mapped_column(Text)
    algorithm: Mapped[str] = mapped_column(Text)
    public_key: Mapped[bytes] = mapped_column(LargeBinary)
    key_fingerprint: Mapped[bytes] = mapped_column(LargeBinary)
    claimed_protection: Mapped[str] = mapped_column(Text)
    verified_protection: Mapped[str | None] = mapped_column(Text)
    sealed_verifier: Mapped[bytes] = mapped_column(LargeBinary)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    location_id: Mapped[UUID | None] = mapped_column(ForeignKey("location.id"))
    registered_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    status: Mapped[str] = mapped_column(Text)
    app_version: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(Text)
    release_ring: Mapped[int] = mapped_column(default=0)
    last_contact_at: Mapped[datetime | None]
    battery_pct: Mapped[int | None]
    last_sequence: Mapped[int] = mapped_column(BigInteger)
    acknowledged_through: Mapped[int] = mapped_column(BigInteger)
    judged_through: Mapped[int] = mapped_column(BigInteger)
    effective_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]
    revocation_reason: Mapped[str | None] = mapped_column(Text)
    revoked_at_sequence: Mapped[int | None] = mapped_column(BigInteger)
    revoked_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    suspended_at: Mapped[datetime | None]
    suspension_reason: Mapped[str | None] = mapped_column(Text)
    suspension_note: Mapped[str | None] = mapped_column(Text)
    suspended_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    replaces_device_id: Mapped[UUID | None] = mapped_column(ForeignKey("device.id"))
    replaced_last_sequence: Mapped[int | None] = mapped_column(BigInteger)
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    approved_at: Mapped[datetime | None]
    flagged_at: Mapped[datetime | None]
    flag_reason: Mapped[str | None] = mapped_column(Text)


def to_key(row: DeviceRow) -> PublicKey:
    return PublicKey(row.algorithm, row.public_key)  # type: ignore[arg-type]


def _suspension(row: DeviceRow) -> Suspension | None:
    """None on a phone that the previous release put on hold."""
    if row.suspended_at is None or row.suspension_reason is None:
        return None
    reason = SuspensionReason(row.suspension_reason)
    return Suspension(row.suspended_at, reason, row.suspension_note or "", row.suspended_by)


def to_device(row: DeviceRow) -> Device:
    revocation = None
    if row.revoked_at and row.revocation_reason and row.revoked_at_sequence is not None:
        revocation = Revocation(
            row.revoked_at,
            RevocationReason(row.revocation_reason),
            row.revoked_at_sequence,
            row.revoked_by,
        )
    replaces = None
    if row.replaces_device_id:
        replaces = Replacement(row.replaces_device_id, row.replaced_last_sequence)
    return Device(
        id=row.id,
        version=row.version,
        kind=DeviceKind(row.kind),
        owner=Owner(row.organisation_id, row.user_id, row.location_id),
        key=DeviceKey(to_key(row), KeyProtection(row.claimed_protection)),
        status=DeviceStatus(row.status),
        registered_by=row.registered_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
        app_version=row.app_version,
        model=row.model,
        log=LogPosition(
            row.acknowledged_through, row.judged_through, row.last_sequence, row.effective_at
        ),
        replaces=replaces,
        approved_by=row.approved_by,
        approved_at=row.approved_at,
        revocation=revocation,
        last_contact_at=row.last_contact_at,
        battery_pct=row.battery_pct,
        flagged_at=row.flagged_at,
        flag_reason=row.flag_reason,
        suspension=_suspension(row),
    )
