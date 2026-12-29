from datetime import datetime
from typing import get_args
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.features.access_grants.domain.grant import DeliveryMode, GrantPurpose, GrantStatus
from app.features.access_grants.domain.holder import HolderKind
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned
from easylocker_rules.custody import HolderKind as CustodyHolderKind

LIVE_STATUSES = tuple(
    status.value for status in (GrantStatus.ISSUED, GrantStatus.PUSHED, GrantStatus.ARMED)
)
LIVE = "status IN ('issued', 'pushed', 'armed')"


class AccessGrantRow(Identified, Versioned, Guarded, Updated, Base):
    """The seller and the recipient both have a part in a grant, so no organisation owns it."""

    __tablename__ = "access_grant"
    __table_args__ = (
        one_of("purpose", *(purpose.value for purpose in GrantPurpose), name="purpose"),
        one_of("delivery_mode", *(mode.value for mode in DeliveryMode), name="delivery_mode"),
        one_of("status", *(status.value for status in GrantStatus), name="status"),
        one_of("holder_kind", *(kind.value for kind in HolderKind), name="holder_kind"),
        CheckConstraint(
            "CASE purpose WHEN 'collect' THEN holder_kind = 'seller'"
            " WHEN 'return' THEN holder_kind = 'seller'"
            " WHEN 'handover' THEN holder_kind = 'recipient' AND holder_id = parcel_id"
            " WHEN 'deposit' THEN holder_kind = 'rider'"
            " AND holder_id IS NOT DISTINCT FROM bound_rider_id"
            " WHEN 'transfer' THEN holder_kind IN ('rider', 'location')"
            " ELSE holder_kind = 'technician' END",
            name="code_holder",
        ),
        CheckConstraint(
            "leg_id IS NOT NULL OR purpose IN ('handover', 'service')", name="needs_leg"
        ),
        CheckConstraint(
            f"(code_ciphertext IS NOT NULL) = ({LIVE})", name="code_kept_only_while_live"
        ),
        CheckConstraint(
            "(status = 'consumed') = (consumed_at IS NOT NULL)"
            " AND (consumed_at IS NULL) = (consumed_handover_id IS NULL)"
            " AND (NOT custody_event_due OR status = 'consumed')",
            name="consumed",
        ),
        CheckConstraint(
            "(status <> 'locked' OR locked_at IS NOT NULL)"
            " AND (status <> 'revoked' OR revoked_at IS NOT NULL)"
            " AND (replaced_by IS NULL OR revoked_at IS NOT NULL)",
            name="closed",
        ),
        CheckConstraint(
            "generation > 0 AND attempt_limit BETWEEN 1 AND 10"
            " AND attempts BETWEEN 0 AND attempt_limit",
            name="counts",
        ),
        CheckConstraint("expires_at > not_before", name="window"),
        CheckConstraint("octet_length(verifier) = 32", name="verifier"),
        Index(
            "uq_access_grant_live",
            "parcel_id",
            "leg_id",
            "purpose",
            unique=True,
            postgresql_where=text(LIVE),
            postgresql_nulls_not_distinct=True,
        ),
        Index(None, "parcel_id", "created_at", "id"),
        Index(None, "expires_at", postgresql_where=text(LIVE)),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    leg_id: Mapped[UUID | None] = mapped_column(ForeignKey("parcel_leg.id"))
    announced_at: Mapped[datetime | None]
    bundle_id: Mapped[UUID | None] = mapped_column(index=True)
    purpose: Mapped[str] = mapped_column(Text)
    delivery_mode: Mapped[str] = mapped_column(Text)
    bound_rider_id: Mapped[UUID | None]
    holder_kind: Mapped[str] = mapped_column(Text)
    holder_id: Mapped[UUID]
    code_ciphertext: Mapped[bytes | None] = mapped_column(LargeBinary)
    verifier: Mapped[bytes] = mapped_column(LargeBinary)
    server_key_id: Mapped[str] = mapped_column(Text)
    attempt_limit: Mapped[int]
    generation: Mapped[int]
    replaced_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("access_grant.id", deferrable=True, initially="DEFERRED")
    )
    not_before: Mapped[datetime]
    expires_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(Text)
    attempts: Mapped[int]
    consumed_at: Mapped[datetime | None]
    consumed_handover_id: Mapped[UUID | None]
    custody_event_due: Mapped[bool]
    locked_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]


class GrantBatchRow(Identified, Guarded, Base):
    """A signed message for one device. Its content is in its items and never changes."""

    __tablename__ = "grant_batch"
    __table_args__ = (
        UniqueConstraint("device_id", "sequence"),
        UniqueConstraint("id", "device_id"),
        CheckConstraint("sequence > 0", name="sequence"),
        CheckConstraint("octet_length(signature) = 64", name="signature"),
        Index(None, "device_id", "sequence", postgresql_where=text("acknowledged_at IS NULL")),
    )

    device_id: Mapped[UUID]
    sequence: Mapped[int] = mapped_column(BigInteger)
    key_id: Mapped[str] = mapped_column(Text)
    signature: Mapped[bytes] = mapped_column(LargeBinary)
    sent_at: Mapped[datetime]
    acknowledged_at: Mapped[datetime | None]


HELD = "action = 'arm' AND forgotten_at IS NULL"


class GrantBatchItemRow(Identified, Guarded, Base):
    """forgotten_at is when a later message told the device to forget what this one armed. A
    device can be sent the same grant again after that."""

    __tablename__ = "grant_batch_item"
    __table_args__ = (
        ForeignKeyConstraint(
            ["grant_batch_id", "device_id"], ["grant_batch.id", "grant_batch.device_id"]
        ),
        Index(
            "uq_grant_batch_item_held",
            "access_grant_id",
            "device_id",
            unique=True,
            postgresql_where=text(HELD),
        ),
        one_of("action", "arm", "revoke", name="action"),
        one_of("from_kind", *get_args(CustodyHolderKind), name="from_kind"),
        one_of("to_kind", *get_args(CustodyHolderKind), name="to_kind"),
        CheckConstraint(
            "num_nonnulls(verifier, handover_id, from_kind, from_id, to_kind, to_id)"
            " = CASE action WHEN 'arm' THEN 6 ELSE 0 END",
            name="content",
        ),
        CheckConstraint("octet_length(verifier) = 32", name="verifier"),
        CheckConstraint("forgotten_at IS NULL OR action = 'arm'", name="forgotten"),
        Index(None, "grant_batch_id"),
        Index(None, "device_id", "access_grant_id"),
        Index("ix_grant_batch_item_held", "device_id", postgresql_where=text(HELD)),
    )

    grant_batch_id: Mapped[UUID]
    device_id: Mapped[UUID]
    access_grant_id: Mapped[UUID] = mapped_column(ForeignKey("access_grant.id"))
    action: Mapped[str] = mapped_column(Text)
    verifier: Mapped[bytes | None] = mapped_column(LargeBinary)
    handover_id: Mapped[UUID | None]
    from_kind: Mapped[str | None] = mapped_column(Text)
    from_id: Mapped[UUID | None]
    to_kind: Mapped[str | None] = mapped_column(Text)
    to_id: Mapped[UUID | None]
    compartment_id: Mapped[UUID | None]
    acknowledged_at: Mapped[datetime | None]
    last_rejection_sequence: Mapped[int | None] = mapped_column(BigInteger)
    forgotten_at: Mapped[datetime | None]


class GrantRejectionRow(Identified, Guarded, Created, Base):
    """One wrong code, typed online or reported by a device. Counts guesses across grants."""

    __tablename__ = "grant_rejection"
    __table_args__ = (
        Index(None, "parcel_id", "created_at"),
        Index(None, "location_id", "created_at"),
        Index(None, "source_id", "created_at"),
        {"info": {APPEND_ONLY: True}},
    )

    access_grant_id: Mapped[UUID] = mapped_column(ForeignKey("access_grant.id"))
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    location_id: Mapped[UUID | None]
    source_id: Mapped[UUID]
