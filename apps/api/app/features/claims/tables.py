from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.features.claims.domain.kinds import (
    ClaimKind,
    ClaimStatus,
    ClaimStep,
    LookBecause,
    NoLimit,
    NotPaid,
    Part,
    Side,
    TermsOf,
)
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded, OrganisationOwned
from app.shared.versioning import Versioned

AMOUNT = Numeric(12, 2)
STILL_OPEN = "status NOT IN ('refused', 'paid', 'closed')"


class ClaimRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """The seller's, because they booked and are the only one who is paid. declared_value to
    terms_id are as they were at booking. reason and evidence are what people typed."""

    __tablename__ = "claim"
    __table_args__ = (
        one_of("kind", *(one.value for one in ClaimKind), name="kind"),
        one_of("told_by", *(one.value for one in Side), name="told_by"),
        one_of("status", *(one.value for one in ClaimStatus), name="status"),
        one_of("not_paid", *(one.value for one in NotPaid), name="not_paid"),
        one_of("no_limit", *(one.value for one in NoLimit), name="no_limit"),
        one_of("terms_of", *(one.value for one in TermsOf), name="terms_of"),
        one_of("look_because", *(one.value for one in LookBecause), name="look_because"),
        CheckConstraint(
            "decided_by <> prepared_by AND second_by <> prepared_by AND second_by <> decided_by",
            name="other_people",
        ),
        CheckConstraint(
            "status NOT IN ('approved', 'refused', 'paid')"
            " OR (decided_by IS NOT NULL AND decided_at IS NOT NULL AND reason IS NOT NULL)",
            name="decided",
        ),
        CheckConstraint(
            "no_limit IS NULL OR status NOT IN ('approved', 'paid') OR second_by IS NOT NULL",
            name="owners_matter",
        ),
        CheckConstraint(
            "num_nonnulls(reason, proven_value, terms_of, prepared_by, goods, price) IN (0, 6)",
            name="prepared",
        ),
        UniqueConstraint("parcel_id"),
        Index(None, "created_at", "id"),
        Index(None, "organisation_id", "created_at", "id"),
        Index("ix_claim_open", "due_at", "id", postgresql_where=text(STILL_OPEN)),
        Index(None, "incident_id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    kind: Mapped[str] = mapped_column(Text)
    told_by: Mapped[str] = mapped_column(Text)
    told_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(Text)
    declared_value: Mapped[Decimal | None] = mapped_column(AMOUNT)
    limit_at_booking: Mapped[Decimal | None] = mapped_column(AMOUNT)
    price_paid: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(Text)
    terms_id: Mapped[UUID | None] = mapped_column(ForeignKey("terms.id"))
    is_sealed: Mapped[bool]
    wall_at: Mapped[datetime]
    alarm_at: Mapped[datetime]
    due_at: Mapped[datetime | None]
    chased_for: Mapped[datetime | None]
    incident_id: Mapped[UUID | None]
    papers_at: Mapped[datetime | None]
    decide_by: Mapped[datetime | None]
    proven_value: Mapped[Decimal | None] = mapped_column(AMOUNT)
    not_paid: Mapped[str | None] = mapped_column(Text)
    no_limit: Mapped[str | None] = mapped_column(Text)
    terms_of: Mapped[str | None] = mapped_column(Text)
    carrier_terms: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[str | None] = mapped_column(Text)
    goods: Mapped[Decimal | None] = mapped_column(AMOUNT)
    price: Mapped[Decimal | None] = mapped_column(AMOUNT)
    prepared_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    second_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
    pay_by: Mapped[datetime | None]
    had_a_part: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    look_because: Mapped[str | None] = mapped_column(Text)


class ClaimNoteRow(Identified, Guarded, Created, Base):
    """Each step, by whom, and what was typed about it."""

    __tablename__ = "claim_note"
    __table_args__ = (
        one_of("step", *(one.value for one in ClaimStep), name="step"),
        one_of("side", *(one.value for one in Side), name="side"),
        Index(None, "claim_id", "created_at", "id"),
        {"info": {APPEND_ONLY: True}},
    )

    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claim.id"))
    step: Mapped[str] = mapped_column(Text)
    side: Mapped[str | None] = mapped_column(Text)
    by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    text: Mapped[str | None] = mapped_column(Text)


class ClaimPaymentRow(Identified, Guarded, Created, Base):
    """paid_by is empty when the provider itself said that the money left."""

    __tablename__ = "claim_payment"
    __table_args__ = (
        one_of("part", *(one.value for one in Part), name="part"),
        UniqueConstraint("claim_id", "part"),
        UniqueConstraint("reference"),
        {"info": {APPEND_ONLY: True}},
    )

    claim_id: Mapped[UUID] = mapped_column(ForeignKey("claim.id"))
    part: Mapped[str] = mapped_column(Text)
    reference: Mapped[str] = mapped_column(Text)
    paid_at: Mapped[datetime]
    paid_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
