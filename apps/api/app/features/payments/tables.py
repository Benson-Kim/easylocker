from collections.abc import Collection, Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.features.payments.domain.bill import BillStatus, TakenAs
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.evidence import Evidence
from app.features.payments.domain.matching import Difference, Finding
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Payment, PaymentStatus, RefundLine
from app.features.payments.domain.portal import PortalKind
from app.features.payments.domain.provider import Because, Verdict
from app.features.payments.domain.refund import RefundOrder, RefundReason, RefundStanding, RefundWay
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.scope import Scope
from app.shared.tenancy import OrganisationOwned, within
from app.shared.versioning import Versioned

AMOUNT = Numeric(12, 2)
OPEN = "status IN ('pending', 'unknown')"
UNDERWAY = f"({OPEN} OR paid_but_unsettled)"
IS_PROMPT = "direction = 'in' AND method = 'mpesa_stk'"


class FeeBillRow(Identified, OrganisationOwned, Updated, Base):
    """The price of one parcel or several, which a seller pays at once. The payments for it are in
    `payment`, with this as their subject."""

    __tablename__ = "fee_bill"
    __table_args__ = (
        one_of("status", *(status.value for status in BillStatus), name="status"),
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("reference ~ '^[1-9][0-9]{9}$'", name="reference"),
        CheckConstraint(
            "(status = 'open') = (ended_at IS NULL)"
            " AND (status = 'paid') = (paid_by_payment_id IS NOT NULL)",
            name="ended",
        ),
        Index(None, "seller_organisation_id", "created_at", "id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    reference: Mapped[str] = mapped_column(Text, unique=True)
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    status: Mapped[str] = mapped_column(Text)
    asked_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    paid_by_payment_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("payment.id", use_alter=True, name="fk_fee_bill_paid_by_payment_id_payment"),
        unique=True,
    )
    ended_at: Mapped[datetime | None]


class FeeBillLineRow(Identified, OrganisationOwned, Updated, Base):
    """`is_held` is true while the bill is open or paid. The index on it is what keeps a parcel
    from being paid for twice."""

    __tablename__ = "fee_bill_line"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount"),
        UniqueConstraint("fee_bill_id", "parcel_id"),
        Index("uq_fee_bill_line_held", "parcel_id", unique=True, postgresql_where=text("is_held")),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    fee_bill_id: Mapped[UUID] = mapped_column(ForeignKey("fee_bill.id"))
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    is_held: Mapped[bool]


class FeeBillPartRow(Identified, Created, Base):
    """What a line is made of, for whom, and whose money it is by the contract of that day."""

    __tablename__ = "fee_bill_part"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="amount"),
        one_of("taken_as", *(taken.value for taken in TakenAs), name="taken_as"),
        UniqueConstraint("fee_bill_line_id", "place"),
        Index(None, "payee_organisation_id"),
        {"info": {APPEND_ONLY: True}},
    )

    fee_bill_line_id: Mapped[UUID] = mapped_column(ForeignKey("fee_bill_line.id"))
    place: Mapped[int]
    label: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    payee_organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    taken_as: Mapped[str] = mapped_column(Text)


class PaymentRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """One prompt, one transfer that a payer made, or one refund. Never what a buyer pays a seller:
    no kind for it exists."""

    __tablename__ = "payment"
    __table_args__ = (
        one_of("subject_kind", *(kind.value for kind in SubjectKind), name="subject_kind"),
        one_of("direction", *(direction.value for direction in Direction), name="direction"),
        one_of("kind", *(kind.value for kind in PaymentKind), name="kind"),
        one_of("method", *(method.value for method in PaymentMethod), name="method"),
        one_of("status", *(status.value for status in PaymentStatus), name="status"),
        one_of("failed_because", *(reason.value for reason in Because), name="failed_because"),
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint(
            "(direction = 'out') = (kind IN ('refund', 'compensation'))"
            " AND (kind = 'refund') = (refund_of_id IS NOT NULL)"
            " AND (kind = 'compensation') = (payee_phone IS NOT NULL)",
            name="only_refunds_and_claims_go_out",
        ),
        CheckConstraint(
            "num_nulls(reported_amount, reported_currency) IN (0, 2)"
            " AND num_nulls(confirmed_amount, confirmed_currency) IN (0, 2)"
            " AND num_nulls(held_amount, held_currency) IN (0, 2)",
            name="amounts_have_a_currency",
        ),
        UniqueConstraint("provider", "prompt_reference"),
        Index(
            "uq_payment_one_prompt",
            "subject_kind",
            "subject_id",
            unique=True,
            postgresql_where=text(f"{IS_PROMPT} AND {UNDERWAY}"),
        ),
        Index(
            "uq_payment_confirmed_receipt",
            "provider",
            "direction",
            "confirmed_receipt",
            unique=True,
            postgresql_where=text("confirmed_receipt IS NOT NULL"),
        ),
        Index(None, "subject_kind", "subject_id"),
        Index(None, "refund_of_id"),
        Index(None, "provider", "confirmed_at"),
        Index("ix_payment_statement", "seller_organisation_id", "confirmed_at"),
        Index("ix_payment_query_due", "next_query_at", postgresql_where=text("query_due")),
        Index("ix_payment_open", "created_at", "id", postgresql_where=text(OPEN)),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    subject_kind: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[UUID]
    direction: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    method: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(Text)
    idempotency_key: Mapped[str] = mapped_column(Text, unique=True)
    payer_phone: Mapped[str | None] = mapped_column(Text)
    payee_phone: Mapped[str | None] = mapped_column(Text)
    account_reference: Mapped[str | None] = mapped_column(Text)
    refund_of_id: Mapped[UUID | None] = mapped_column(ForeignKey("payment.id"))
    status: Mapped[str] = mapped_column(Text)
    failed_because: Mapped[str | None] = mapped_column(Text)
    prompt_sent_at: Mapped[datetime | None]
    prompt_reference: Mapped[str | None] = mapped_column(Text)
    first_heard_at: Mapped[datetime | None]
    unknown_since: Mapped[datetime | None]
    settled_at: Mapped[datetime | None]
    confirmed_at: Mapped[datetime | None]
    reported_amount: Mapped[Decimal | None] = mapped_column(AMOUNT)
    reported_currency: Mapped[str | None] = mapped_column(CHAR(3))
    reported_receipt: Mapped[str | None] = mapped_column(Text)
    confirmed_amount: Mapped[Decimal | None] = mapped_column(AMOUNT)
    confirmed_currency: Mapped[str | None] = mapped_column(CHAR(3))
    confirmed_receipt: Mapped[str | None] = mapped_column(Text)
    paid_but_unsettled: Mapped[bool]
    held_amount: Mapped[Decimal | None] = mapped_column(AMOUNT)
    held_currency: Mapped[str | None] = mapped_column(CHAR(3))
    query_due: Mapped[bool]
    queries_asked: Mapped[int]
    next_query_at: Mapped[datetime | None]
    cases_raised: Mapped[list[str]] = mapped_column(ARRAY(Text))
    returns_held_money: Mapped[bool]
    """Of a refund: what goes back never paid the bill."""


class PaymentQueryRow(Identified, Updated, Base):
    """A question we asked a provider. Its id comes back with the answer."""

    __tablename__ = "payment_query"
    __table_args__ = (
        Index(None, "provider", "created_at"),
        Index(None, "payment_id"),
    )

    payment_id: Mapped[UUID] = mapped_column(ForeignKey("payment.id"))
    provider: Mapped[str] = mapped_column(Text)
    answered_at: Mapped[datetime | None]


class PaymentEventRow(Identified, Created, Base):
    """What a callback said, for good. It has no phone number and no name. Without a payment it is
    money or news that fits nothing we know."""

    __tablename__ = "payment_event"
    __table_args__ = (
        one_of("verdict", *(verdict.value for verdict in Verdict), name="verdict"),
        UniqueConstraint("provider", "provider_event_id"),
        Index(None, "payment_id"),
        Index(None, "provider", "prompt_reference"),
        Index(
            "ix_payment_event_unmatched",
            "created_at",
            "id",
            postgresql_where=text("payment_id IS NULL"),
        ),
        {"info": {APPEND_ONLY: True}},
    )

    payment_id: Mapped[UUID | None] = mapped_column(ForeignKey("payment.id"))
    provider: Mapped[str] = mapped_column(Text)
    provider_event_id: Mapped[str] = mapped_column(Text)
    prompt_reference: Mapped[str] = mapped_column(Text)
    verdict: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal | None] = mapped_column(AMOUNT)
    currency: Mapped[str | None] = mapped_column(CHAR(3))
    receipt: Mapped[str | None] = mapped_column(Text)
    typed_account: Mapped[str | None] = mapped_column(Text)


class ReceivedMoneyRow(Identified, Updated, Base):
    """Every receipt we heard of, once. Without a payment it is money whose owner somebody has to
    find. `typed_account` is what the payer typed, and can be a phone number or a name."""

    __tablename__ = "received_money"
    __table_args__ = (
        UniqueConstraint("provider", "receipt"),
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("ended_at IS NULL OR ended_by_id IS NOT NULL", name="ended_by_a_person"),
        Index(None, "payment_id"),
        Index(None, "provider", "listed_at"),
        Index(
            "ix_received_money_to_place",
            "created_at",
            "id",
            postgresql_where=text("listed_at IS NOT NULL AND looked_at IS NULL"),
        ),
        Index(
            "ix_received_money_nobodys",
            "created_at",
            "id",
            postgresql_where=text("payment_id IS NULL AND ended_at IS NULL"),
        ),
    )

    provider: Mapped[str] = mapped_column(Text)
    receipt: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    typed_account: Mapped[str] = mapped_column(Text)
    happened_at: Mapped[datetime | None]
    listed_at: Mapped[datetime | None]
    looked_at: Mapped[datetime | None]
    payment_id: Mapped[UUID | None] = mapped_column(ForeignKey("payment.id"))
    ended_at: Mapped[datetime | None]
    ended_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


class ProviderSweepRow(Identified, Updated, Base):
    """One reading of the provider's list of money, from `since` to `created_at`."""

    __tablename__ = "provider_sweep"
    __table_args__ = (Index(None, "provider", "created_at"),)

    provider: Mapped[str] = mapped_column(Text)
    since: Mapped[datetime]
    finished_at: Mapped[datetime | None]
    failed_at: Mapped[datetime | None]
    lines: Mapped[int | None]
    new_lines: Mapped[int | None]


class RefundOrderRow(Identified, Updated, Base):
    """Who wanted money to go back and who agreed. For a payment it has the id of the refund's own
    row in `payment`."""

    __tablename__ = "refund_order"
    __table_args__ = (
        one_of("reason", *(reason.value for reason in RefundReason), name="reason"),
        one_of("way", *(way.value for way in RefundWay), name="way"),
        one_of("standing", *(standing.value for standing in RefundStanding), name="standing"),
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("num_nonnulls(payment_id, received_money_id) = 1", name="of_one_thing"),
        CheckConstraint("asked_by_id <> decided_by_id OR standing = 'declined'", name="two_people"),
        CheckConstraint("(standing = 'done') = (receipt IS NOT NULL)", name="done_with_a_receipt"),
        CheckConstraint(
            "asked_by_id IS NOT NULL OR reason = 'cancelled'", name="the_system_returns_cancelled"
        ),
        Index(None, "payment_id"),
        Index(None, "parcel_id"),
        Index(None, "asked_by_id", "created_at"),
        Index(
            "uq_refund_order_received_money",
            "received_money_id",
            unique=True,
            postgresql_where=text(
                "received_money_id IS NOT NULL AND standing NOT IN ('declined', 'failed')"
            ),
        ),
        Index(
            "uq_refund_order_receipt",
            "receipt",
            unique=True,
            postgresql_where=text("receipt IS NOT NULL"),
        ),
        Index(
            "ix_refund_order_open", "created_at", "id", postgresql_where=text("ended_at IS NULL")
        ),
    )

    payment_id: Mapped[UUID | None] = mapped_column(ForeignKey("payment.id"))
    received_money_id: Mapped[UUID | None] = mapped_column(ForeignKey("received_money.id"))
    parcel_id: Mapped[UUID | None] = mapped_column(ForeignKey("parcel.id"))
    follows_id: Mapped[UUID | None] = mapped_column(ForeignKey("refund_order.id"))
    claim_id: Mapped[UUID | None]
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    reason: Mapped[str] = mapped_column(Text)
    way: Mapped[str] = mapped_column(Text)
    standing: Mapped[str] = mapped_column(Text)
    asked_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
    returned_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    receipt: Mapped[str | None] = mapped_column(Text)
    ended_at: Mapped[datetime | None]


class PayoutNumberRow(Identified, OrganisationOwned, Updated, Base):
    """Where we pay a seller what a claim decided. Never changed: a new one ends the one before, and
    all are kept. `created_at` is when it was set."""

    __tablename__ = "payout_number"
    __table_args__ = (
        CheckConstraint("phone ~ '^[+]254[0-9]{9}$'", name="phone"),
        UniqueConstraint("seller_organisation_id", "version"),
        Index(
            "uq_payout_number_current",
            "seller_organisation_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    version: Mapped[int]
    phone: Mapped[str] = mapped_column(Text)
    registered_name: Mapped[str] = mapped_column(Text)
    set_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    ended_at: Mapped[datetime | None]


class PayoutOrderRow(Identified, OrganisationOwned, Updated, Base):
    """What a claim decided, on its way to the seller. It has the id of its own row in `payment`."""

    __tablename__ = "payout_order"
    __table_args__ = (
        one_of("way", *(way.value for way in RefundWay), name="way"),
        one_of("standing", *(standing.value for standing in RefundStanding), name="standing"),
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("asked_by_id <> decided_by_id OR standing = 'declined'", name="two_people"),
        CheckConstraint("(standing = 'done') = (receipt IS NOT NULL)", name="done_with_a_receipt"),
        Index(
            "uq_payout_order_claim",
            "claim_id",
            unique=True,
            postgresql_where=text("standing NOT IN ('declined', 'failed')"),
        ),
        Index(
            "uq_payout_order_receipt",
            "receipt",
            unique=True,
            postgresql_where=text("receipt IS NOT NULL"),
        ),
        Index(None, "seller_organisation_id", "created_at"),
        Index(
            "ix_payout_order_open", "created_at", "id", postgresql_where=text("ended_at IS NULL")
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    claim_id: Mapped[UUID]
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    payout_number_id: Mapped[UUID] = mapped_column(ForeignKey("payout_number.id"))
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    way: Mapped[str] = mapped_column(Text)
    standing: Mapped[str] = mapped_column(Text)
    asked_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
    returned_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    receipt: Mapped[str | None] = mapped_column(Text)
    ended_at: Mapped[datetime | None]


class DailyMatchRow(Identified, Updated, Base):
    """One day of the provider's list against our records. `is_whole` is false when
    nobody could read all of the list for that day."""

    __tablename__ = "daily_match"
    __table_args__ = (UniqueConstraint("provider", "day"),)

    provider: Mapped[str] = mapped_column(Text)
    day: Mapped[date]
    is_whole: Mapped[bool]
    lines: Mapped[int]
    lines_total: Mapped[Decimal] = mapped_column(AMOUNT)
    payments: Mapped[int]
    payments_total: Mapped[Decimal] = mapped_column(AMOUNT)
    refunds: Mapped[int]
    refunds_total: Mapped[Decimal] = mapped_column(AMOUNT)


class PortalStatementRow(Identified, Created, Base):
    """A file from the provider's portal that a person handed in. The file itself is not kept."""

    __tablename__ = "portal_statement"
    __table_args__ = (
        UniqueConstraint("provider", "sha256"),
        {"info": {APPEND_ONLY: True}},
    )

    provider: Mapped[str] = mapped_column(Text)
    month: Mapped[date]
    sha256: Mapped[str] = mapped_column(Text)
    lines: Mapped[int]
    repeated: Mapped[int]
    not_completed: Mapped[int]
    is_unbroken: Mapped[bool]
    begins_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    read_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


class PortalLineRow(Identified, Created, Base):
    """One row of such a file, without the names and phones in it. It proves nothing about money:
    a person can have changed the file."""

    __tablename__ = "portal_line"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in PortalKind), name="kind"),
        CheckConstraint("amount > 0", name="amount"),
        UniqueConstraint("provider", "receipt", "is_out", "kind"),
        Index(None, "portal_statement_id"),
        Index(None, "about_receipt"),
        {"info": {APPEND_ONLY: True}},
    )

    portal_statement_id: Mapped[UUID] = mapped_column(ForeignKey("portal_statement.id"))
    provider: Mapped[str] = mapped_column(Text)
    receipt: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime]
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    is_out: Mapped[bool]
    kind: Mapped[str] = mapped_column(Text)
    about_receipt: Mapped[str | None] = mapped_column(Text)


class MatchDifferenceRow(Identified, Updated, Base):
    """Something that one side has and the other has not, until somebody of finance looked."""

    __tablename__ = "match_difference"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in Difference), name="kind"),
        one_of("finding", *(finding.value for finding in Finding), name="finding"),
        CheckConstraint(
            "num_nonnulls(payment_id, received_money_id, refund_order_id, payout_order_id,"
            " portal_line_id) = 1",
            name="of_one_thing",
        ),
        CheckConstraint("num_nulls(finding, found_by_id, found_at) IN (0, 3)", name="who_looked"),
        UniqueConstraint("kind", "payment_id"),
        UniqueConstraint("kind", "received_money_id"),
        UniqueConstraint("kind", "refund_order_id"),
        UniqueConstraint("kind", "payout_order_id"),
        UniqueConstraint("kind", "portal_line_id"),
        CheckConstraint(
            "(daily_match_id IS NULL) = (portal_line_id IS NOT NULL)", name="found_by_one"
        ),
        Index(None, "daily_match_id"),
        Index(
            "ix_match_difference_open",
            "created_at",
            "id",
            postgresql_where=text("closed_at IS NULL"),
        ),
    )

    daily_match_id: Mapped[UUID | None] = mapped_column(ForeignKey("daily_match.id"))
    kind: Mapped[str] = mapped_column(Text)
    payment_id: Mapped[UUID | None] = mapped_column(ForeignKey("payment.id"))
    received_money_id: Mapped[UUID | None] = mapped_column(ForeignKey("received_money.id"))
    refund_order_id: Mapped[UUID | None] = mapped_column(ForeignKey("refund_order.id"))
    payout_order_id: Mapped[UUID | None] = mapped_column(ForeignKey("payout_order.id"))
    portal_line_id: Mapped[UUID | None] = mapped_column(ForeignKey("portal_line.id"))
    ours: Mapped[Decimal | None] = mapped_column(AMOUNT)
    theirs: Mapped[Decimal | None] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CHAR(3))
    due_at: Mapped[datetime]
    finding: Mapped[str | None] = mapped_column(Text)
    found_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    found_at: Mapped[datetime | None]
    closed_at: Mapped[datetime | None]


class FinanceCaseRow(Identified, Updated, Base):
    """Something about a payment that a person of finance has to settle by `due_at`."""

    __tablename__ = "finance_case"
    __table_args__ = (
        one_of("reason", *(reason.value for reason in FinanceCaseReason), name="reason"),
        UniqueConstraint("payment_id", "reason"),
        Index("ix_finance_case_open", "due_at", "id", postgresql_where=text("closed_at IS NULL")),
    )

    payment_id: Mapped[UUID] = mapped_column(ForeignKey("payment.id"))
    reason: Mapped[str] = mapped_column(Text)
    due_at: Mapped[datetime]
    closed_at: Mapped[datetime | None]


def money_of(amount: Decimal | None, currency: str | None) -> Money | None:
    return Money(amount, currency) if amount is not None and currency is not None else None


def terms_values(terms: PaymentTerms) -> dict[str, Any]:
    return {
        "subject_kind": terms.subject.kind.value,
        "subject_id": terms.subject.id,
        "direction": terms.direction.value,
        "kind": terms.kind.value,
        "amount": terms.money.amount,
        "currency": terms.money.currency,
        "method": terms.method.value,
        "provider": terms.provider,
        "idempotency_key": terms.idempotency_key,
        "payer_phone": terms.payer_phone,
        "account_reference": terms.account_reference,
        "refund_of_id": terms.refund_of,
        "payee_phone": terms.payee_phone,
    }


def state_values(payment: Payment) -> dict[str, Any]:
    evidence, held = payment.evidence, payment.held_money
    reported, confirmed = evidence.reported_amount, evidence.confirmed_amount
    return {
        "status": payment.status.value,
        "failed_because": payment.failed_because.value if payment.failed_because else None,
        "prompt_sent_at": payment.prompt_sent_at,
        "prompt_reference": payment.prompt_reference,
        "first_heard_at": payment.first_heard_at,
        "unknown_since": payment.unknown_since,
        "settled_at": payment.settled_at,
        "confirmed_at": payment.confirmed_at,
        "reported_amount": reported.amount if reported else None,
        "reported_currency": reported.currency if reported else None,
        "reported_receipt": evidence.reported_receipt,
        "confirmed_amount": confirmed.amount if confirmed else None,
        "confirmed_currency": confirmed.currency if confirmed else None,
        "confirmed_receipt": evidence.confirmed_receipt,
        "paid_but_unsettled": payment.paid_but_unsettled,
        "held_amount": held.amount if held else None,
        "held_currency": held.currency if held else None,
        "query_due": payment.query_due,
        "queries_asked": payment.queries_asked,
        "next_query_at": payment.next_query_at,
        "cases_raised": sorted(reason.value for reason in payment.cases_raised),
    }


def _terms(row: PaymentRow) -> PaymentTerms:
    return PaymentTerms(
        subject=PaymentSubject(SubjectKind(row.subject_kind), row.subject_id),
        kind=PaymentKind(row.kind),
        direction=Direction(row.direction),
        money=Money(row.amount, row.currency),
        method=PaymentMethod(row.method),
        provider=row.provider,
        idempotency_key=row.idempotency_key,
        payer_phone=row.payer_phone,
        account_reference=row.account_reference,
        refund_of=row.refund_of_id,
        payee_phone=row.payee_phone,
    )


def payment_of(
    row: PaymentRow,
    asked: frozenset[UUID] = frozenset(),
    heard: frozenset[str] = frozenset(),
    refunds: Sequence[PaymentRow] = (),
) -> Payment:
    """Without what was asked and heard it is good for reading only."""
    return Payment(
        id=row.id,
        terms=_terms(row),
        created_at=row.created_at,
        status=PaymentStatus(row.status),
        prompt_sent_at=row.prompt_sent_at,
        prompt_reference=row.prompt_reference,
        first_heard_at=row.first_heard_at,
        unknown_since=row.unknown_since,
        settled_at=row.settled_at,
        confirmed_at=row.confirmed_at,
        failed_because=Because(row.failed_because) if row.failed_because else None,
        evidence=Evidence(
            money_of(row.reported_amount, row.reported_currency),
            money_of(row.confirmed_amount, row.confirmed_currency),
            row.reported_receipt,
            row.confirmed_receipt,
        ),
        paid_but_unsettled=row.paid_but_unsettled,
        held_money=money_of(row.held_amount, row.held_currency),
        query_due=row.query_due,
        queries_asked=row.queries_asked,
        next_query_at=row.next_query_at,
        open_query_ids=asked,
        seen_event_ids=heard,
        cases_raised=frozenset(FinanceCaseReason(reason) for reason in row.cases_raised),
        refunds={refund.id: _refund_line(refund) for refund in refunds},
    )


def _refund_line(row: PaymentRow) -> RefundLine:
    refund = payment_of(row)
    return RefundLine(
        row.idempotency_key, refund.terms.money, refund.as_refund_state(), row.returns_held_money
    )


def refunds_of(session: Session, payment_ids: Collection[UUID]) -> Mapping[UUID, list[PaymentRow]]:
    row = PaymentRow
    statement = select(row).where(row.refund_of_id.in_(payment_ids)).order_by(row.created_at)
    found: dict[UUID, list[PaymentRow]] = {}
    for refund in session.scalars(within(statement, row, Scope.all_organisations())):
        if refund.refund_of_id is not None:
            found.setdefault(refund.refund_of_id, []).append(refund)
    return found


def order_of(row: RefundOrderRow) -> RefundOrder:
    return RefundOrder(
        id=row.id,
        money=Money(row.amount, row.currency),
        reason=RefundReason(row.reason),
        way=RefundWay(row.way),
        created_at=row.created_at,
        payment_id=row.payment_id,
        received_id=row.received_money_id,
        parcel_id=row.parcel_id,
        follows=row.follows_id,
        claim_id=row.claim_id,
        asked_by=row.asked_by_id,
        standing=RefundStanding(row.standing),
        decided_by=row.decided_by_id,
        decided_at=row.decided_at,
        returned_by=row.returned_by_id,
        receipt=row.receipt,
        ended_at=row.ended_at,
    )
