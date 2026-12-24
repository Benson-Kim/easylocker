from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from app.features.payments.domain.charging import open_charge
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import (
    Direction,
    Disposition,
    Payment,
    PaymentKind,
    PaymentMethod,
    PaymentStatus,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
)
from app.features.payments.domain.provider import PromptUnanswered, Verdict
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


@dataclass
class Till:
    """The steps a command handler will take, over the fake provider."""

    script: Script
    time: datetime = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
    payment: Payment = field(init=False)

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
        request = PromptRequest(self.payment.id, "key-1", FEE, PaymentMethod.MPESA_STK, None)
        reply = self.port.request_prompt(request)
        self.payment.note_prompt_reply(reply, self.time)
        return reply

    def wait(self, duration: timedelta):
        self.time += duration
        return [self.payment.apply_event(event) for event in self.gateway.due_callbacks()]

    def ask(self):
        query = StatusQuery(self.payment.id, "key-1", self.payment.prompt_reference)
        return self.payment.apply_status_answer(self.port.query_status(query))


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


def test_a_forged_success_does_not_settle_a_failed_payment() -> None:
    till = Till(Script(Verdict.FAILED, callbacks=(Callback(Verdict.PAID),)))
    till.wait(5 * SECOND)
    assert till.payment.status is PaymentStatus.PENDING
    till.ask()
    assert till.payment.status is PaymentStatus.FAILED


def test_a_timed_out_request_is_settled_by_our_own_key_and_not_sent_twice() -> None:
    till = Till(Script(reply=Reply.TIME_OUT, callbacks=()))
    assert till.payment.prompt_reference is None
    assert till.prompt() == PromptUnanswered()
    assert till.gateway.prompts_sent == 1
    till.ask()
    assert till.payment.status is PaymentStatus.PAID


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


def test_a_wrong_amount_at_the_provider_is_not_a_payment() -> None:
    till = Till(Script(amount=Money(Decimal("1"), "KES"), callbacks=()))
    till.ask()
    assert till.payment.status is PaymentStatus.UNKNOWN


def test_a_refund_travels_the_same_road() -> None:
    till = Till(Script())
    till.ask()
    refund = till.payment.request_refund(UUID(int=2), FEE, "refund-1", till.time)
    request = RefundRequest(refund.id, "refund-1", FEE, till.payment.receipt)
    refund.note_prompt_reply(till.port.request_refund(request), till.time)
    till.port.request_refund(request)
    assert till.gateway.refunds_sent == 1
    query = StatusQuery(refund.id, "refund-1", refund.prompt_reference)
    refund.apply_status_answer(till.port.query_status(query))
    till.payment.note_refund(refund)
    assert till.payment.status is PaymentStatus.REFUNDED
