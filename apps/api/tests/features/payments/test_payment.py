from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import product
from random import Random
from uuid import UUID

import pytest

from app.features.payments.domain.charging import open_charge
from app.features.payments.domain.errors import (
    AlreadyPaidError,
    IdempotencyKeyReusedError,
    InvalidPaymentError,
    NotRefundableError,
    PromptUnresolvedError,
    ProviderMismatchError,
    RefundAlreadyRequestedError,
    RefundTooLargeError,
)
from app.features.payments.domain.events import (
    FinanceCaseReason,
    FinanceCaseRequired,
    PaymentRefunded,
    PaymentRequested,
    PaymentSettled,
    StatusQueryDue,
)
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
    RefundState,
    SubjectKind,
)
from app.features.payments.domain.provider import (
    PromptAccepted,
    PromptRefused,
    PromptUnanswered,
    ProviderEvent,
    StatusAnswer,
    Verdict,
)

S = PaymentStatus
NOW = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
WAIT = timedelta(seconds=90)
DEADLINE = timedelta(hours=24)
FEE = Money(Decimal("150.00"), "KES")
PARCEL = PaymentSubject(SubjectKind.PARCEL, UUID(int=100))
OPEN = {S.PENDING, S.UNKNOWN}
CLOSED_UNPAID = {S.FAILED, S.CANCELLED, S.EXPIRED}
STATUS_FOR = {
    Verdict.PAID: S.PAID,
    Verdict.FAILED: S.FAILED,
    Verdict.CANCELLED: S.CANCELLED,
    Verdict.EXPIRED: S.EXPIRED,
}


def kes(amount: str) -> Money:
    return Money(Decimal(amount), "KES")


def terms(key="key-1", kind=PaymentKind.PLATFORM_FEE, method=PaymentMethod.MPESA_STK, **changes):
    fields = {
        "subject": PARCEL,
        "kind": kind,
        "direction": Direction.IN,
        "money": FEE,
        "method": method,
        "provider": "fake",
        "idempotency_key": key,
        "payer_phone": "+254700000001",
    }
    return PaymentTerms(**{**fields, **changes})


def event(verdict, event_id=None, reference="prompt-1", provider="fake", amount=None):
    return ProviderEvent(
        event_id or f"event-{verdict.value}", provider, reference, verdict, NOW, amount
    )


def answer(verdict, amount=None, reference="prompt-1", provider="fake"):
    return StatusAnswer(provider, verdict, NOW, reference, amount, "receipt-1")


def payment_in(status, number=1, **changes) -> Payment:
    payment = Payment(UUID(int=number), terms(**changes), NOW)
    payment.note_prompt_reply(PromptAccepted("prompt-1"), NOW)
    if status is S.UNKNOWN:
        payment.stop_waiting(NOW + WAIT, WAIT)
    elif status in {S.PARTIALLY_REFUNDED, S.REFUNDED}:
        payment.apply_status_answer(answer(Verdict.PAID, payment.terms.money))
        give_back(payment, 900, kes("50") if status is S.PARTIALLY_REFUNDED else FEE)
    elif status is not S.PENDING:
        verdict = next(v for v, settled in STATUS_FOR.items() if settled is status)
        payment.apply_status_answer(answer(verdict, payment.terms.money))
    assert payment.status is status
    return payment


def give_back(payment: Payment, number: int, money: Money) -> Payment:
    refund = payment.request_refund(UUID(int=number), money, f"refund-{number}", NOW)
    refund.apply_status_answer(answer(Verdict.PAID, money, reference=f"reversal-{number}"))
    payment.note_refund(refund)
    return refund


@pytest.mark.parametrize(("status", "verdict"), list(product(S, Verdict)))
def test_a_callback_never_moves_a_payment(status, verdict) -> None:
    payment = payment_in(status)

    outcome = payment.apply_event(event(verdict))

    assert payment.status is status
    assert payment.seen_event_ids == {event(verdict).event_id}
    asks = status in OPEN or (status in CLOSED_UNPAID and verdict is Verdict.PAID)
    assert outcome.events == ((StatusQueryDue(payment.id),) if asks else ())
    assert outcome.disposition is (Disposition.RECORDED if status in OPEN else Disposition.IGNORED)


@pytest.mark.parametrize(("status", "verdict"), list(product(S, Verdict)))
def test_a_status_answer_settles_only_an_open_payment(status, verdict) -> None:
    payment = payment_in(status)

    outcome = payment.apply_status_answer(answer(verdict))

    if status in OPEN and verdict is not Verdict.UNDECIDED:
        assert payment.status is STATUS_FOR[verdict]
        assert outcome.events == (PaymentSettled(payment.id, STATUS_FOR[verdict].value),)
        return
    assert payment.status is status
    contradicted = status in CLOSED_UNPAID and verdict is Verdict.PAID
    case = FinanceCaseRequired(payment.id, FinanceCaseReason.PAID_AFTER_CLOSING)
    assert outcome.events == ((case,) if contradicted else ())


@pytest.mark.parametrize("status", S)
@pytest.mark.parametrize("reply", [PromptAccepted("prompt-1"), PromptRefused(), PromptUnanswered()])
def test_a_prompt_reply_never_moves_a_prompt_the_provider_accepted(status, reply) -> None:
    payment = payment_in(status)
    payment.note_prompt_reply(reply, NOW)
    assert payment.status is status


@pytest.mark.parametrize("status", S)
def test_only_a_pending_payment_becomes_unknown(status) -> None:
    payment = payment_in(status)
    outcome = payment.stop_waiting(NOW + WAIT, WAIT)
    moved = status is S.PENDING
    assert payment.status is (S.UNKNOWN if moved else status)
    assert outcome.events == ((StatusQueryDue(payment.id),) if moved else ())


@pytest.mark.parametrize("status", S)
def test_only_an_unknown_payment_can_miss_its_deadline(status) -> None:
    payment = payment_in(status)
    outcome = payment.check_unknown_deadline(NOW + WAIT + DEADLINE, DEADLINE)
    assert payment.status is status
    case = FinanceCaseRequired(payment.id, FinanceCaseReason.UNRESOLVED)
    assert outcome.events == ((case,) if status is S.UNKNOWN else ())


@pytest.mark.parametrize("status", S)
def test_only_a_paid_payment_can_be_refunded(status) -> None:
    payment = payment_in(status)
    if status in {S.PAID, S.PARTIALLY_REFUNDED}:
        refund = payment.request_refund(UUID(int=2), kes("1"), "refund-2", NOW)
        assert refund.status is S.PENDING
        assert refund.terms.direction is Direction.OUT
        assert refund.terms.refund_of == payment.id
    else:
        with pytest.raises(NotRefundableError):
            payment.request_refund(UUID(int=2), kes("1"), "refund-2", NOW)
    assert payment.status is status


def test_the_wait_and_the_deadline_start_exactly_on_time() -> None:
    payment = payment_in(S.PENDING)
    tick = timedelta(microseconds=1)
    assert payment.stop_waiting(NOW + WAIT - tick, WAIT).disposition is Disposition.IGNORED
    assert payment.stop_waiting(NOW + WAIT, WAIT).disposition is Disposition.MOVED
    due = NOW + WAIT + DEADLINE
    assert payment.check_unknown_deadline(due - tick, DEADLINE).events == ()
    assert len(payment.check_unknown_deadline(due, DEADLINE).events) == 1
    assert payment.check_unknown_deadline(due, DEADLINE).events == ()
    assert payment.status is S.UNKNOWN


def test_an_unknown_payment_past_its_deadline_can_still_be_settled() -> None:
    payment = payment_in(S.UNKNOWN)
    payment.check_unknown_deadline(NOW + WAIT + DEADLINE, DEADLINE)
    payment.apply_status_answer(answer(Verdict.PAID))
    assert payment.status is S.PAID


def test_a_duplicate_event_is_applied_once() -> None:
    payment = payment_in(S.PENDING)
    first = payment.apply_event(event(Verdict.PAID))
    second = payment.apply_event(event(Verdict.PAID))
    assert first.events == (StatusQueryDue(payment.id),)
    assert (second.disposition, second.events) == (Disposition.DUPLICATE, ())


@pytest.mark.parametrize(
    "message",
    [event(Verdict.PAID, reference="prompt-2"), event(Verdict.PAID, provider="other")],
)
def test_an_event_for_another_prompt_is_refused_and_not_remembered(message) -> None:
    payment = payment_in(S.PENDING)
    with pytest.raises(ProviderMismatchError):
        payment.apply_event(message)
    assert payment.seen_event_ids == frozenset()


@pytest.mark.parametrize(
    "message",
    [answer(Verdict.PAID, reference="prompt-2"), answer(Verdict.PAID, provider="other")],
)
def test_an_answer_about_another_prompt_settles_nothing(message) -> None:
    payment = payment_in(S.UNKNOWN)
    with pytest.raises(ProviderMismatchError):
        payment.apply_status_answer(message)
    assert payment.status is S.UNKNOWN


def test_a_second_prompt_reference_is_refused() -> None:
    payment = payment_in(S.PENDING)
    with pytest.raises(ProviderMismatchError):
        payment.note_prompt_reply(PromptAccepted("prompt-2"), NOW)
    assert payment.prompt_reference == "prompt-1"


@pytest.mark.parametrize("status", OPEN)
def test_a_wrong_amount_is_held_for_finance(status) -> None:
    payment = payment_in(status)
    outcome = payment.apply_status_answer(answer(Verdict.PAID, kes("1")))
    assert payment.status is S.UNKNOWN
    assert outcome.events == (
        FinanceCaseRequired(payment.id, FinanceCaseReason.AMOUNT_NOT_CONFIRMED),
    )


@pytest.mark.parametrize("method", PaymentMethod)
def test_a_missing_amount_is_accepted_only_where_we_fixed_it(method) -> None:
    payment = payment_in(S.PENDING, method=method)
    payment.apply_status_answer(answer(Verdict.PAID))
    payer_chooses = method in {PaymentMethod.MPESA_PAYBILL, PaymentMethod.BANK_TRANSFER}
    assert payment.status is (S.UNKNOWN if payer_chooses else S.PAID)


def test_a_callback_with_a_wrong_amount_opens_a_case_and_moves_nothing() -> None:
    payment = payment_in(S.PENDING)
    outcome = payment.apply_event(event(Verdict.PAID, amount=kes("1")))
    case = FinanceCaseRequired(payment.id, FinanceCaseReason.AMOUNT_NOT_CONFIRMED)
    assert outcome.events == (StatusQueryDue(payment.id), case)
    assert payment.status is S.PENDING


def test_a_refused_prompt_fails_only_when_it_never_reached_the_payer() -> None:
    payment = Payment(UUID(int=1), terms(), NOW)
    payment.note_prompt_reply(PromptRefused(), NOW)
    assert payment.status is S.FAILED

    heard_of = Payment(UUID(int=2), terms(), NOW)
    heard_of.apply_event(event(Verdict.PAID))
    heard_of.note_prompt_reply(PromptRefused(), NOW)
    assert heard_of.status is S.PENDING


def test_an_unanswered_prompt_stays_open_and_is_asked_about() -> None:
    payment = Payment(UUID(int=1), terms(), NOW)
    outcome = payment.note_prompt_reply(PromptUnanswered(), NOW)
    assert payment.status is S.PENDING
    assert outcome.events == (StatusQueryDue(payment.id),)


@pytest.mark.parametrize("status", OPEN)
@pytest.mark.parametrize("kind", [PaymentKind.PLATFORM_FEE, PaymentKind.STORAGE_EXTENSION])
def test_no_new_prompt_while_one_is_unresolved(status, kind) -> None:
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2", kind), NOW, [payment_in(status)])


def test_no_new_prompt_after_money_arrived_on_a_closed_payment() -> None:
    payment = payment_in(S.EXPIRED)
    payment.apply_status_answer(answer(Verdict.PAID))
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [payment])


@pytest.mark.parametrize("status", [S.PAID, S.PARTIALLY_REFUNDED])
def test_a_paid_fee_is_not_charged_again(status) -> None:
    with pytest.raises(AlreadyPaidError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [payment_in(status)])


@pytest.mark.parametrize("status", [*CLOSED_UNPAID, S.REFUNDED])
def test_a_closed_payment_allows_a_new_charge(status) -> None:
    assert open_charge(UUID(int=2), terms("key-2"), NOW, [payment_in(status)]).is_new


def test_storage_can_be_extended_more_than_once() -> None:
    paid = payment_in(S.PAID, kind=PaymentKind.STORAGE_EXTENSION)
    again = terms("key-2", PaymentKind.STORAGE_EXTENSION)
    assert open_charge(UUID(int=2), again, NOW, [paid]).is_new


@pytest.mark.parametrize("status", S)
def test_a_double_tap_returns_the_first_payment(status) -> None:
    first = payment_in(status)
    charge = open_charge(UUID(int=2), terms(), NOW, [first])
    assert charge.payment is first
    assert not charge.is_new


def test_a_new_charge_announces_itself_and_keeps_its_key() -> None:
    charge = open_charge(UUID(int=2), terms(), NOW, [])
    assert charge.events == (PaymentRequested(UUID(int=2)),)
    with pytest.raises(AttributeError):
        charge.payment.terms.idempotency_key = "other"


def test_one_key_cannot_carry_two_amounts() -> None:
    first = payment_in(S.PAID)
    with pytest.raises(IdempotencyKeyReusedError):
        open_charge(UUID(int=2), terms(money=kes("1")), NOW, [first])


@pytest.mark.parametrize(
    "bad",
    [
        Decimal("-1"),
        Decimal("NaN"),
        Decimal("sNaN"),
        Decimal("Infinity"),
        Decimal("0.001"),
        Decimal("10000000000"),
        1.5,
        1,
        True,
        "1",
    ],
)
def test_amounts_that_are_not_money_are_refused(bad) -> None:
    with pytest.raises(InvalidPaymentError):
        Money(bad, "KES")


@pytest.mark.parametrize(
    "changes",
    [
        {"money": Money(Decimal(0), "KES")},
        {"idempotency_key": ""},
        {"direction": Direction.OUT},
        {"kind": PaymentKind.REFUND},
        {"kind": PaymentKind.REFUND, "direction": Direction.OUT},
        {"refund_of": UUID(int=9)},
    ],
)
def test_terms_that_make_no_sense_are_refused(changes) -> None:
    with pytest.raises(InvalidPaymentError):
        PaymentTerms(**{**vars(terms()), **changes})


def test_an_unsettled_refund_keeps_its_amount_held() -> None:
    payment = payment_in(S.PAID)
    refund = payment.request_refund(UUID(int=2), kes("100"), "refund-2", NOW)
    refund.stop_waiting(NOW + WAIT, WAIT)
    payment.note_refund(refund)
    with pytest.raises(RefundTooLargeError):
        payment.request_refund(UUID(int=3), kes("50.01"), "refund-3", NOW)
    assert payment.refundable == kes("50")


def test_a_failed_refund_frees_its_amount_until_it_turns_out_paid() -> None:
    payment = payment_in(S.PAID)
    refund = payment.request_refund(UUID(int=2), FEE, "refund-2", NOW)
    refund.apply_status_answer(answer(Verdict.FAILED))
    payment.note_refund(refund)
    assert payment.refundable == FEE

    refund.apply_status_answer(answer(Verdict.PAID))
    payment.note_refund(refund)
    assert payment.refunds[refund.id].state is RefundState.HELD
    assert payment.refundable.is_zero()


def test_partial_refunds_add_up_to_a_full_one() -> None:
    payment = payment_in(S.PAID)
    give_back(payment, 2, kes("50"))
    assert payment.status is S.PARTIALLY_REFUNDED
    refund = give_back(payment, 3, kes("100"))
    assert payment.status is S.REFUNDED
    assert payment.note_refund(refund).events == ()


def test_refunds_are_reported_once_and_belong_to_their_payment() -> None:
    payment = payment_in(S.PAID)
    refund = payment.request_refund(UUID(int=2), kes("50"), "refund-2", NOW)
    refund.apply_status_answer(answer(Verdict.PAID))
    assert payment.note_refund(refund).events == (
        PaymentRefunded(payment.id, refund.id, "partially_refunded"),
    )
    with pytest.raises(NotRefundableError):
        payment_in(S.PAID, number=7).note_refund(refund)
    with pytest.raises(NotRefundableError):
        refund.request_refund(UUID(int=4), kes("1"), "refund-4", NOW)


def test_a_repeated_refund_request_holds_nothing_more() -> None:
    payment = payment_in(S.PAID)
    payment.request_refund(UUID(int=2), kes("50"), "refund-2", NOW)
    with pytest.raises(RefundAlreadyRequestedError):
        payment.request_refund(UUID(int=3), kes("50"), "refund-2", NOW)
    assert payment.refundable == kes("100")


def test_a_refund_in_another_currency_is_refused() -> None:
    payment = payment_in(S.PAID)
    with pytest.raises(InvalidPaymentError):
        payment.request_refund(UUID(int=2), Money(Decimal("1"), "USD"), "refund-2", NOW)
    assert payment.refunds == {}


@pytest.mark.parametrize("seed", range(40))
def test_refunds_never_exceed_the_paid_amount(seed) -> None:
    random = Random(seed)  # noqa: S311
    payment = payment_in(S.PAID)
    refunds: list[Payment] = []
    for number in range(2, 60):
        if refunds and random.random() < 0.5:
            refund = random.choice(refunds)
            refund.apply_status_answer(answer(random.choice(list(Verdict)), refund.terms.money))
            payment.note_refund(refund)
        else:
            money = Money(Decimal(random.randint(1, 9000)) / 100, "KES")
            try:
                refunds.append(
                    payment.request_refund(UUID(int=number), money, f"refund-{number}", NOW)
                )
            except (RefundTooLargeError, NotRefundableError):
                continue
        returned = sum(r.terms.money.amount for r in refunds if r.status is S.PAID)
        assert returned <= FEE.amount
        assert (payment.status is S.REFUNDED) == (returned == FEE.amount)


def test_private_details_stay_out_of_reprs() -> None:
    payment = payment_in(S.PAID)
    assert "receipt-1" not in repr(payment)
    assert "254700000001" not in repr(payment)


def test_times_without_a_zone_are_refused() -> None:
    with pytest.raises(InvalidPaymentError):
        Payment(UUID(int=1), terms(), NOW.replace(tzinfo=None))
