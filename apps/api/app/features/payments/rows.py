"""Between a payment and its row, for whoever changes it and whoever shows it."""

from decimal import Decimal
from typing import Any
from uuid import UUID

from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.evidence import Evidence
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Payment, PaymentStatus
from app.features.payments.domain.provider import Because
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.features.payments.tables import PaymentRow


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
    )


def payment_of(
    row: PaymentRow,
    asked: frozenset[UUID] = frozenset(),
    heard: frozenset[str] = frozenset(),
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
    )
