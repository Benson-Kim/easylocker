from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import count
from uuid import UUID

import pytest

from app.features.payments.domain.charging import open_charge
from app.features.payments.domain.errors import PromptAlreadySentError
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Disposition, Payment, PaymentStatus
from app.features.payments.domain.provider import QueryAsked, Verdict
from app.features.payments.domain.query_budget import QueryBudget
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.features.payments.fakes import Callback, Reply, Script, ScriptedPaymentGateway
from app.features.payments.ports import (
    PaymentGateway,
    PromptRequest,
    RefundRequest,
    StatusQuery,
)

FEE = Money(Decimal("150"), "KES")
WAIT = timedelta(seconds=90)
SECOND = timedelta(seconds=1)
BUDGET = QueryBudget(20, SECOND, 5 * SECOND, 100, SECOND)


@dataclass
class Till:
    """The steps a command handler will take, over the fake provider."""

    script: Script
    time: datetime = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
    payment: Payment = field(init=False)
    query_numbers: count = field(default_factory=lambda: count(100))

    def __post_init__(self) -> None:
        self.gateway = ScriptedPaymentGateway(lambda: self.time, scripts=[self.script])
        self.port: PaymentGateway = self.gateway
        terms = PaymentTerms(
            PaymentSubject(SubjectKind.PARCEL, UUID(int=9)),
            PaymentKind.PLATFORM_FEE,
            Direction.IN,
            FEE,
            PaymentMethod.MPESA_STK,
            "fake",
            "key-1",
        )
        self.payment = open_charge(UUID(int=1), terms, self.time, []).payment
        self.prompt()

    def prompt(self):
        self.payment.begin_prompt(self.time)
        request = PromptRequest(self.payment.id, "key-1", FEE, PaymentMethod.MPESA_STK, None)
        self.payment.note_prompt_reply(self.port.request_prompt(request), self.time)

    def wait(self, duration: timedelta):
        self.time += duration
        return [self.payment.apply_event(event) for event in self.gateway.due_callbacks()]

    def ask(self, payment: Payment | None = None):
        payment = payment or self.payment
        self.time = max(self.time, payment.next_query_at or self.time)
        query_id = UUID(int=next(self.query_numbers))
        assert payment.begin_query(query_id, self.time, [], BUDGET, 0).decision.allowed
        terms = payment.terms
        query = StatusQuery(
            query_id,
            payment.id,
            terms.idempotency_key,
            terms.direction,
            terms.method,
            payment.prompt_reference,
            payment.evidence.receipt,
        )
        reply = self.port.query_status(query)
        return reply if isinstance(reply, QueryAsked) else payment.apply_status_answer(reply)

    def begin_refund(self) -> Payment:
        refund = self.payment.request_refund(UUID(int=2), FEE, "refund-1", self.time).refund
        refund.begin_prompt(self.time)
        request = RefundRequest(refund.id, "refund-1", FEE, self.payment.evidence.receipt)
        refund.note_prompt_reply(self.port.request_refund(request), self.time)
        return refund


@pytest.mark.parametrize("verdict", [v for v in Verdict if v is not Verdict.UNDECIDED])
def test_a_callback_leads_to_a_query_that_settles(verdict) -> None:
    till = Till(Script(verdict, callbacks=(Callback(verdict),)))
    [outcome] = till.wait(5 * SECOND)
    assert outcome.events
    till.ask()
    assert till.payment.status.value == verdict.value


def test_a_lost_callback_is_settled_by_the_query() -> None:
    till = Till(Script(callbacks=()))
    assert till.wait(WAIT) == []
    till.payment.stop_waiting(till.time, WAIT)
    assert till.payment.status is PaymentStatus.UNKNOWN
    till.ask()
    assert till.payment.status is PaymentStatus.PAID


def test_a_late_callback_after_the_query_changes_nothing() -> None:
    till = Till(Script(callbacks=(Callback(Verdict.PAID, 2 * WAIT),)))
    till.wait(WAIT)
    till.payment.stop_waiting(till.time, WAIT)
    till.ask()
    settled_at = till.payment.settled_at
    [late] = till.wait(WAIT)
    assert (late.disposition, late.events) == (Disposition.IGNORED, ())
    assert till.payment.status is PaymentStatus.PAID
    assert till.payment.settled_at == settled_at


def test_duplicate_callbacks_are_applied_once() -> None:
    till = Till(Script(callbacks=(Callback(Verdict.PAID), Callback(Verdict.PAID))))
    assert [o.disposition for o in till.wait(5 * SECOND)] == [
        Disposition.RECORDED,
        Disposition.DUPLICATE,
    ]


def test_out_of_order_callbacks_do_not_undo_a_payment() -> None:
    till = Till(
        Script(callbacks=(Callback(Verdict.FAILED, 9 * SECOND), Callback(Verdict.PAID, SECOND)))
    )
    till.wait(SECOND)
    till.ask()
    till.wait(8 * SECOND)
    assert till.payment.status is PaymentStatus.PAID


def test_a_forged_success_settles_nothing_and_is_looked_into() -> None:
    till = Till(Script(Verdict.FAILED, callbacks=(Callback(Verdict.PAID),)))
    till.wait(5 * SECOND)
    assert till.payment.status is PaymentStatus.PENDING
    till.ask()
    assert till.payment.status is PaymentStatus.UNKNOWN
    assert FinanceCaseReason.CONTRADICTED in till.payment.cases_raised


def test_a_timed_out_request_is_settled_by_our_own_key_and_not_sent_twice() -> None:
    till = Till(Script(reply=Reply.TIME_OUT, callbacks=()))
    assert till.payment.status is PaymentStatus.UNKNOWN
    with pytest.raises(PromptAlreadySentError):
        till.prompt()
    assert till.gateway.prompts_sent == 1
    till.ask()
    assert till.payment.status is PaymentStatus.PAID


def test_the_fake_prompts_again_for_a_repeated_request_as_the_provider_would() -> None:
    till = Till(Script())
    request = PromptRequest(till.payment.id, "key-1", FEE, PaymentMethod.MPESA_STK, None)
    assert till.port.request_prompt(request).prompt_reference != till.payment.prompt_reference
    assert till.gateway.prompts_sent == 2


def test_a_refused_request_fails_at_once_and_sends_no_callback() -> None:
    till = Till(Script(reply=Reply.REFUSE))
    assert till.payment.status is PaymentStatus.FAILED
    assert till.wait(WAIT) == []


def test_an_undecided_query_leaves_the_payment_open() -> None:
    till = Till(Script(callbacks=(), undecided_queries=1))
    till.ask()
    assert till.payment.status is PaymentStatus.PENDING
    till.ask()
    assert till.payment.status is PaymentStatus.PAID


@pytest.mark.parametrize(
    "script",
    [
        Script(amount=Money(Decimal("1"), "KES"), callbacks=(), query_reports_amount=True),
        Script(amount=Money(Decimal("1"), "KES")),
        Script(reported_amount=Money(Decimal("150"), "UGX")),
    ],
)
def test_a_wrong_amount_from_the_provider_is_not_a_payment(script) -> None:
    till = Till(script)
    till.wait(5 * SECOND)
    till.ask()
    assert till.payment.status is PaymentStatus.UNKNOWN


def test_a_refund_settles_from_the_result_of_our_own_query() -> None:
    till = Till(Script())
    till.wait(5 * SECOND)
    till.ask()
    till.gateway.scripts.append(Script(answers_after=30 * SECOND))
    refund = till.begin_refund()
    assert till.ask(refund) == QueryAsked()
    assert till.gateway.due_answers() == []
    assert refund.status is PaymentStatus.PENDING
    till.time += 30 * SECOND
    [result] = till.gateway.due_answers()
    refund.apply_status_answer(result)
    till.payment.note_refund(refund)
    assert till.payment.status is PaymentStatus.REFUNDED


def test_a_refund_without_an_answer_is_unknown_and_keeps_its_amount_held() -> None:
    till = Till(Script())
    till.wait(5 * SECOND)
    till.ask()
    till.gateway.scripts.append(Script(reply=Reply.TIME_OUT, callbacks=()))
    refund = till.begin_refund()
    till.payment.note_refund(refund)
    assert refund.status is PaymentStatus.UNKNOWN
    assert till.payment.refundable.is_zero()
