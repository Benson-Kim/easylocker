from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, Index, Numeric, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.pay_on_delivery.domain.record import (
    UNSETTLED,
    Channel,
    CodStatus,
    ConfirmedBy,
    Settlement,
    WaiveReason,
)
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import OrganisationOwned
from app.shared.versioning import Versioned

POCHI = r"~ '^\+254[17][0-9]{8}$'"
TILL = "~ '^[1-9][0-9]{4,6}$'"
TO_SETTLE = "to_settle_since IS NOT NULL AND settled_at IS NULL"
_UNSETTLED = ", ".join(f"'{status.value}'" for status in UNSETTLED)


class SellerProfileRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """What a seller sets up about money. The balance of fees joins it later."""

    __tablename__ = "seller_profile"
    __table_args__ = (
        CheckConstraint(f"default_till {TILL}", name="default_till"),
        CheckConstraint(f"pochi_number {POCHI}", name="pochi_number"),
        CheckConstraint("num_nonnulls(default_till, pochi_number) = 1", name="one_payee"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"), unique=True)
    default_till: Mapped[str | None] = mapped_column(Text)
    pochi_number: Mapped[str | None] = mapped_column(Text)
    payee_name: Mapped[str | None] = mapped_column(Text)


class CodRecordRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """What one recipient owes one seller. It has no balance: the platform never holds this
    money. It has no payee only when it was booked before payees were kept."""

    __tablename__ = "cod_record"
    __table_args__ = (
        one_of("status", *(status.value for status in CodStatus), name="status"),
        one_of(
            "confirmed_by_kind", *(kind.value for kind in ConfirmedBy), name="confirmed_by_kind"
        ),
        one_of("waive_reason", *(reason.value for reason in WaiveReason), name="waive_reason"),
        one_of("seller_asked_by", *(channel.value for channel in Channel), name="seller_asked_by"),
        CheckConstraint(
            "(seller_asked_at IS NULL) = (seller_asked_by IS NULL)"
            " AND num_nonnulls(seller_asked_at, seller_ask_failed_at) < 2",
            name="seller_asked",
        ),
        one_of("settlement", *(how.value for how in Settlement), name="settlement"),
        CheckConstraint(
            "(to_settle_since IS NOT NULL OR num_nonnulls(settlement_with_support_since,"
            " repaid_at, settled_at) = 0)"
            " AND (repaid_at IS NULL) = (repaid_by_id IS NULL)"
            " AND num_nulls(settled_at, settled_by_id, settlement, settlement_note) IN (0, 4)",
            name="settled",
        ),
        CheckConstraint("expected > 0", name="expected"),
        CheckConstraint(f"payee_till {TILL}", name="payee_till"),
        CheckConstraint(f"payee_pochi {POCHI}", name="payee_pochi"),
        CheckConstraint("num_nonnulls(payee_till, payee_pochi) < 2", name="one_payee"),
        CheckConstraint(
            "(claimed_at IS NULL) = (claim_event_id IS NULL)"
            " AND (status <> 'EXPECTED' OR claimed_at IS NULL)"
            " AND (status NOT IN ('CLAIMED_PAID', 'DISPUTED') OR claimed_at IS NOT NULL)",
            name="claimed",
        ),
        CheckConstraint(
            "(status = 'CONFIRMED') = (confirmed_at IS NOT NULL)"
            " AND (confirmed_at IS NULL) = (confirmed_by_kind IS NULL)"
            " AND (confirmed_by_kind IS NULL OR confirmed_by_kind = 'till_integration'"
            " OR confirmed_by_id IS NOT NULL)",
            name="confirmed",
        ),
        CheckConstraint(
            "(status <> 'DISPUTED' OR disputed_at IS NOT NULL)"
            " AND (disputed_at IS NULL) = (disputed_by_id IS NULL)",
            name="disputed",
        ),
        CheckConstraint(
            "(status = 'WAIVED') = (waived_at IS NOT NULL)"
            " AND num_nulls(waived_at, waived_by_id, waive_reason) IN (0, 3)",
            name="waived",
        ),
        Index(None, "seller_organisation_id", "status", "created_at", "id"),
        Index(
            "ix_cod_record_unsettled",
            "created_at",
            "id",
            postgresql_where=text(f"status IN ({_UNSETTLED})"),
        ),
        Index(
            "ix_cod_record_unanswered",
            "claimed_at",
            postgresql_where=text("status = 'CLAIMED_PAID'"),
        ),
        Index(
            "ix_cod_record_to_settle",
            "created_at",
            "id",
            postgresql_where=text(TO_SETTLE),
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"), unique=True)
    expected: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(CHAR(3))
    payee_till: Mapped[str | None] = mapped_column(Text)
    payee_pochi: Mapped[str | None] = mapped_column(Text)
    payee_name: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    claimed_at: Mapped[datetime | None]
    claim_event_id: Mapped[UUID | None]
    seller_reminded_at: Mapped[datetime | None]
    recipient_told_at: Mapped[datetime | None]
    with_support_since: Mapped[datetime | None]
    confirmed_at: Mapped[datetime | None]
    confirmed_by_kind: Mapped[str | None] = mapped_column(Text)
    confirmed_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    disputed_at: Mapped[datetime | None]
    disputed_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    waived_at: Mapped[datetime | None]
    waived_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    waive_reason: Mapped[str | None] = mapped_column(Text)
    waive_note: Mapped[str | None] = mapped_column(Text)
    claims: Mapped[int] = mapped_column(server_default=text("0"))
    wait_ended_at: Mapped[datetime | None]
    to_settle_since: Mapped[datetime | None]
    settlement_with_support_since: Mapped[datetime | None]
    repaid_at: Mapped[datetime | None]
    repaid_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    settled_at: Mapped[datetime | None]
    settled_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    settlement: Mapped[str | None] = mapped_column(Text)
    settlement_note: Mapped[str | None] = mapped_column(Text)
    claim_made_at: Mapped[datetime | None]
    seller_asked_at: Mapped[datetime | None]
    seller_asked_by: Mapped[str | None] = mapped_column(Text)
    seller_ask_failed_at: Mapped[datetime | None]
