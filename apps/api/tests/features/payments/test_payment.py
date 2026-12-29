from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import count, product
from random import Random
from uuid import UUID

import pytest

from app.features.payments.domain.charging import flag_double_payments, open_charge
from app.features.payments.domain.errors import (
    AlreadyPaidError,
    AmountDisputedError,
    IdempotencyKeyReusedError,
    InvalidPaymentError,
    NothingHeldError,
    NotRefundableError,
    PromptAlreadySentError,
    PromptUnresolvedError,
    ProviderMismatchError,
    ReceiptMissingError,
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
    Disposition,
    Payment,
    PaymentStatus,
    RefundState,
)
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptRefused,
    PromptUnanswered,
    ProviderEvent,
    StatusAnswer,
    Verdict,
)
from app.features.payments.domain.query_budget import QueryBudget
from app.features.payments.domain.terms import (
    Direction,
    PaymentKind,
    PaymentMethod,
    PaymentSubject,
    PaymentTerms,
    SubjectKind,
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
        "account_reference": "EL-100",
    }
    return PaymentTerms(**{**fields, **changes})


def event(verdict, receipt=None, reference="prompt-1", provider="fake", amount=None):
    return ProviderEvent(provider, reference, verdict, NOW, amount, receipt)


BUDGET = QueryBudget(10_000, timedelta(seconds=1), timedelta(minutes=1), 5, timedelta(seconds=1))
query_numbers = count(1_000)


def ask(payment: Payment) -> UUID:
    query_id = UUID(int=next(query_numbers))
    payment.query_due = True
    asked = payment.begin_query(query_id, payment.next_query_at or NOW, [], BUDGET, jitter=0)
    assert asked.decision.allowed
    return query_id


def answer(payment, verdict, amount=None, receipt=None, **changes) -> StatusAnswer:
    """An answer to a fresh query of ours, unless `query_id` says otherwise."""
    fields = {
        "query_id": changes.get("query_id") or ask(payment),
        "payment_id": payment.id,
        "provider": "fake",
        "verdict": verdict,
        "answered_at": NOW,
        "prompt_reference": payment.prompt_reference or "prompt-1",
        "amount": amount,
        "receipt": receipt,
    }
    return StatusAnswer(**{**fields, **changes})


def tell(payment, verdict, amount=None, receipt=None, **changes):
    return payment.apply_status_answer(answer(payment, verdict, amount, receipt, **changes))


def sent(number=1, **changes) -> Payment:
    payment = Payment(UUID(int=number), terms(**changes), NOW)
    if not payment.terms.payer_starts:
        payment.begin_prompt(NOW)
    return payment


def payment_in(status, number=1, **changes) -> Payment:
    payment = sent(number, **changes)
    if not payment.terms.payer_starts:
        payment.note_prompt_reply(PromptAccepted("prompt-1"), NOW)
    if status is S.UNKNOWN:
        payment.stop_waiting(NOW + WAIT, WAIT)
    elif status in {S.PAID, S.PARTIALLY_REFUNDED, S.REFUNDED}:
        tell(payment, Verdict.PAID, payment.terms.money, "receipt-1")
        if status is not S.PAID:
            give_back(payment, 900, kes("50") if status is S.PARTIALLY_REFUNDED else FEE)
    elif status is not S.PENDING:
        tell(payment, next(v for v, settled in STATUS_FOR.items() if settled is status))
    assert payment.status is status
    payment.query_due = False
    return payment


def refund_of(payment: Payment, number: int, money: Money) -> Payment:
    started = payment.request_refund(UUID(int=number), money, f"refund-{number}", NOW)
    return started.refund


def give_back(payment: Payment, number: int, money: Money) -> Payment:
    refund = refund_of(payment, number, money)
    tell(refund, Verdict.PAID, money, prompt_reference=f"reversal-{number}")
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

    outcome = tell(payment, verdict)

    if status in OPEN and verdict is not Verdict.UNDECIDED:
        assert payment.status is STATUS_FOR[verdict]
        assert outcome.events == (PaymentSettled(payment.id, STATUS_FOR[verdict].value),)
        return
    assert payment.status is status
    if status in OPEN:
        assert outcome.events == (StatusQueryDue(payment.id),)
        return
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
        refund = refund_of(payment, 2, kes("1"))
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
    tell(payment, Verdict.PAID)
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
    "wrong",
    [
        {"prompt_reference": "prompt-2"},
        {"prompt_reference": None},
        {"provider": "other"},
        {"payment_id": UUID(int=77)},
    ],
)
def test_an_answer_that_is_not_about_this_prompt_settles_nothing(wrong) -> None:
    payment = payment_in(S.UNKNOWN)
    with pytest.raises(ProviderMismatchError):
        tell(payment, Verdict.PAID, **wrong)
    assert payment.status is S.UNKNOWN


@pytest.mark.parametrize("status", [S.UNKNOWN, S.FAILED, S.PAID])
def test_a_result_for_a_query_we_never_sent_is_only_a_hint(status) -> None:
    payment = payment_in(status)
    outcome = tell(payment, Verdict.PAID, query_id=UUID(int=5))
    assert payment.status is status
    assert outcome.events == (() if status is S.PAID else (StatusQueryDue(payment.id),))


def test_an_answer_is_used_once() -> None:
    payment = payment_in(S.UNKNOWN)
    query_id = ask(payment)
    tell(payment, Verdict.UNDECIDED, query_id=query_id)
    tell(payment, Verdict.PAID, query_id=query_id)
    assert payment.status is S.UNKNOWN


@pytest.mark.parametrize("says_no", [Verdict.FAILED, Verdict.CANCELLED, Verdict.EXPIRED])
def test_a_no_against_a_reported_receipt_never_frees_the_payer_to_be_asked_again(says_no) -> None:
    payment = payment_in(S.PENDING)
    payment.apply_event(event(Verdict.PAID, "receipt-1", amount=FEE))
    outcome = tell(payment, says_no)
    assert payment.status is S.UNKNOWN
    assert FinanceCaseRequired(payment.id, FinanceCaseReason.CONTRADICTED) in outcome.events
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [payment])
    tell(payment, Verdict.PAID, FEE, "receipt-1")
    assert payment.status is S.PAID


def test_a_receipt_that_the_provider_does_not_know_ends_a_forged_report() -> None:
    payment = payment_in(S.PENDING)
    payment.apply_event(event(Verdict.PAID, "receipt-1", amount=FEE))
    tell(payment, Verdict.CANCELLED, denies_report=True, because=Because.CANCELLED_BY_PAYER)
    assert payment.status is S.CANCELLED
    assert payment.failed_because is Because.CANCELLED_BY_PAYER


def test_a_second_prompt_reference_is_refused() -> None:
    payment = payment_in(S.PENDING)
    with pytest.raises(ProviderMismatchError):
        payment.note_prompt_reply(PromptAccepted("prompt-2"), NOW)
    assert payment.prompt_reference == "prompt-1"


@pytest.mark.parametrize("status", sorted(OPEN))
def test_a_wrong_amount_is_held_for_finance(status) -> None:
    payment = payment_in(status)
    outcome = tell(payment, Verdict.PAID, kes("1"))
    assert payment.status is S.UNKNOWN
    assert payment.held_money == kes("1")
    assert outcome.events == (
        FinanceCaseRequired(payment.id, FinanceCaseReason.AMOUNT_NOT_CONFIRMED),
    )


CALLBACK_SAYS_1 = "callback says 1"


@pytest.mark.parametrize(
    ("steps", "status"),
    [
        ([CALLBACK_SAYS_1, (Verdict.PAID, None)], S.UNKNOWN),
        ([(Verdict.PAID, kes("1")), (Verdict.PAID, None)], S.UNKNOWN),
        ([(Verdict.PAID, kes("1")), (Verdict.FAILED, None)], S.UNKNOWN),
        ([(Verdict.PAID, None), CALLBACK_SAYS_1], S.PAID),
        ([CALLBACK_SAYS_1, (Verdict.PAID, None), (Verdict.PAID, FEE)], S.PAID),
        ([CALLBACK_SAYS_1, (Verdict.FAILED, None)], S.UNKNOWN),
    ],
)
def test_a_disputed_amount_is_not_settled_by_an_answer_without_one(steps, status) -> None:
    payment = payment_in(S.PENDING)
    events = []
    for step in steps:
        if step == CALLBACK_SAYS_1:
            events += payment.apply_event(event(Verdict.PAID, "receipt-1", amount=kes("1"))).events
        else:
            events += tell(payment, *step).events
    assert payment.status is status
    assert FinanceCaseRequired(payment.id, FinanceCaseReason.AMOUNT_NOT_CONFIRMED) in events
    if status is S.UNKNOWN:
        with pytest.raises(PromptUnresolvedError):
            open_charge(UUID(int=2), terms("key-2"), NOW, [payment])


def test_an_amount_disputed_after_settling_blocks_refunds_until_the_provider_states_it() -> None:
    payment = payment_in(S.PENDING)
    tell(payment, Verdict.PAID)
    payment.apply_event(event(Verdict.PAID, "receipt-1", amount=kes("1")))
    with pytest.raises(AmountDisputedError):
        refund_of(payment, 2, FEE)
    tell(payment, Verdict.PAID, kes("1"))
    assert payment.refundable == kes("1")
    give_back(payment, 3, kes("1"))
    assert payment.status is S.REFUNDED


def test_a_later_honest_report_does_not_hide_a_wrong_one() -> None:
    payment = payment_in(S.PENDING)
    payment.apply_event(event(Verdict.PAID, amount=kes("1")))
    payment.apply_event(event(Verdict.PAID, amount=FEE))
    tell(payment, Verdict.PAID)
    assert payment.status is S.UNKNOWN


@pytest.mark.parametrize("method", PaymentMethod)
def test_a_missing_amount_is_accepted_only_where_we_fixed_it(method) -> None:
    payment = payment_in(S.PENDING, method=method)
    tell(payment, Verdict.PAID)
    payer_chooses = method in {PaymentMethod.MPESA_PAYBILL, PaymentMethod.BANK_TRANSFER}
    assert payment.status is (S.UNKNOWN if payer_chooses else S.PAID)


def test_a_callback_with_a_wrong_amount_opens_a_case_and_moves_nothing() -> None:
    payment = payment_in(S.PENDING)
    outcome = payment.apply_event(event(Verdict.PAID, amount=kes("1")))
    case = FinanceCaseRequired(payment.id, FinanceCaseReason.AMOUNT_NOT_CONFIRMED)
    assert outcome.events == (StatusQueryDue(payment.id), case)
    assert payment.status is S.PENDING


def test_a_refused_prompt_fails_only_when_it_never_reached_the_payer() -> None:
    payment = sent()
    payment.note_prompt_reply(PromptRefused(), NOW)
    assert payment.status is S.FAILED

    heard_of = sent(2)
    heard_of.apply_event(event(Verdict.PAID))
    heard_of.note_prompt_reply(PromptRefused(), NOW)
    assert heard_of.status is S.UNKNOWN


def test_a_refusal_after_an_unanswered_prompt_does_not_fail_the_payment() -> None:
    payment = sent()
    payment.note_prompt_reply(PromptUnanswered(), NOW)
    payment.note_prompt_reply(PromptRefused(), NOW)
    assert payment.status is S.UNKNOWN
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [payment])


def test_a_refusal_after_the_wait_does_not_fail_the_payment() -> None:
    payment = sent()
    payment.stop_waiting(NOW + WAIT, WAIT)
    payment.note_prompt_reply(PromptRefused(), NOW)
    assert payment.status is S.UNKNOWN


@pytest.mark.parametrize("status", S)
def test_a_prompt_is_never_sent_twice_after_a_crash(status) -> None:
    with pytest.raises(PromptAlreadySentError):
        payment_in(status).begin_prompt(NOW)


def test_a_reply_without_a_prompt_and_a_prompt_for_a_payers_transfer_are_refused() -> None:
    with pytest.raises(InvalidPaymentError):
        Payment(UUID(int=1), terms(), NOW).note_prompt_reply(PromptRefused(), NOW)
    with pytest.raises(InvalidPaymentError):
        sent(method=PaymentMethod.MPESA_PAYBILL).begin_prompt(NOW)


def test_an_unanswered_prompt_is_unknown_and_asked_about() -> None:
    payment = sent()
    outcome = payment.note_prompt_reply(PromptUnanswered(), NOW)
    assert payment.status is S.UNKNOWN
    assert outcome.events == (StatusQueryDue(payment.id),)


@pytest.mark.parametrize("status", sorted(OPEN))
@pytest.mark.parametrize("kind", [PaymentKind.PLATFORM_FEE, PaymentKind.PENALTY])
def test_no_new_prompt_while_one_is_unresolved(status, kind) -> None:
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2", kind), NOW, [payment_in(status)])


def test_a_paid_payment_of_another_subject_does_not_matter() -> None:
    other = PaymentSubject(SubjectKind.PARCEL, UUID(int=101))
    paid = payment_in(S.PAID, subject=other)
    assert open_charge(UUID(int=2), terms("key-2"), NOW, [paid]).is_new


def test_no_new_prompt_after_money_arrived_on_a_closed_payment() -> None:
    payment = payment_in(S.EXPIRED)
    tell(payment, Verdict.PAID)
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [payment])


@pytest.mark.parametrize("status", [S.PAID, S.PARTIALLY_REFUNDED])
def test_a_paid_fee_is_not_charged_again(status) -> None:
    with pytest.raises(AlreadyPaidError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [payment_in(status)])


@pytest.mark.parametrize("status", [*CLOSED_UNPAID, S.REFUNDED])
def test_a_closed_payment_allows_a_new_charge(status) -> None:
    assert open_charge(UUID(int=2), terms("key-2"), NOW, [payment_in(status)]).is_new


def test_a_storage_extension_is_its_own_subject_and_is_paid_once() -> None:
    kind = PaymentKind.STORAGE_EXTENSION
    first = PaymentSubject(SubjectKind.STORAGE_EXTENSION, UUID(int=1))
    second = PaymentSubject(SubjectKind.STORAGE_EXTENSION, UUID(int=2))
    paid = payment_in(S.PAID, kind=kind, subject=first)
    with pytest.raises(AlreadyPaidError):
        open_charge(UUID(int=2), terms("key-2", kind, subject=first), NOW, [paid])
    assert open_charge(UUID(int=2), terms("key-2", kind, subject=second), NOW, [paid]).is_new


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
        {"money": kes("150.50")},
        {"kind": PaymentKind.STORAGE_EXTENSION},
        {"method": PaymentMethod.MPESA_PAYBILL, "account_reference": None},
    ],
)
def test_terms_that_make_no_sense_are_refused(changes) -> None:
    with pytest.raises(InvalidPaymentError):
        PaymentTerms(**{**vars(terms()), **changes})


def test_an_unsettled_refund_keeps_its_amount_held() -> None:
    payment = payment_in(S.PAID)
    refund = refund_of(payment, 2, kes("100"))
    refund.begin_prompt(NOW)
    refund.stop_waiting(NOW + WAIT, WAIT)
    payment.note_refund(refund)
    with pytest.raises(RefundTooLargeError):
        payment.request_refund(UUID(int=3), kes("50.01"), "refund-3", NOW)
    assert payment.refundable == kes("50")


def test_a_failed_refund_frees_its_amount_until_it_turns_out_paid() -> None:
    payment = payment_in(S.PAID)
    refund = refund_of(payment, 2, FEE)
    tell(refund, Verdict.FAILED)
    payment.note_refund(refund)
    assert payment.refundable == FEE

    tell(refund, Verdict.PAID)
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
    refund = refund_of(payment, 2, kes("50"))
    tell(refund, Verdict.PAID)
    assert payment.note_refund(refund).events == (
        PaymentRefunded(payment.id, refund.id, "partially_refunded"),
    )
    with pytest.raises(NotRefundableError):
        payment_in(S.PAID, number=7).note_refund(refund)
    with pytest.raises(NotRefundableError):
        refund.request_refund(UUID(int=4), kes("1"), "refund-4", NOW)


def test_a_repeated_refund_request_returns_the_first_and_holds_nothing_more() -> None:
    payment = payment_in(S.PAID)
    refund_of(payment, 2, kes("50"))
    again = payment.request_refund(UUID(int=3), kes("50"), "refund-2", NOW)
    assert (again.refund_id, again.refund) == (UUID(int=2), None)
    assert payment.refundable == kes("100")
    with pytest.raises(IdempotencyKeyReusedError):
        payment.request_refund(UUID(int=3), kes("60"), "refund-2", NOW)
    with pytest.raises(RefundAlreadyRequestedError):
        payment.request_refund(UUID(int=2), kes("50"), "refund-3", NOW)


def test_a_refund_cannot_use_the_key_of_the_charge() -> None:
    with pytest.raises(IdempotencyKeyReusedError):
        payment_in(S.PAID).request_refund(UUID(int=2), FEE, "key-1", NOW)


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
            tell(refund, random.choice(list(Verdict)), refund.terms.money)
            payment.note_refund(refund)
        else:
            money = Money(Decimal(random.randint(1, 9000)) / 100, "KES")
            try:
                refunds.append(refund_of(payment, number, money))
            except (RefundTooLargeError, NotRefundableError):
                continue
        returned = sum(r.terms.money.amount for r in refunds if r.status is S.PAID)
        assert returned <= FEE.amount
        assert (payment.status is S.REFUNDED) == (returned == FEE.amount)


def test_private_details_stay_out_of_reprs() -> None:
    payment = payment_in(S.PAID)
    payment.apply_event(event(Verdict.PAID, "receipt-9"))
    assert "receipt-" not in repr(payment)
    assert "254700000001" not in repr(payment)


def test_times_without_a_zone_are_refused() -> None:
    with pytest.raises(InvalidPaymentError):
        Payment(UUID(int=1), terms(), NOW.replace(tzinfo=None))


def test_the_receipt_from_a_callback_survives_a_query_without_one() -> None:
    payment = payment_in(S.PENDING)
    payment.apply_event(event(Verdict.PAID, "receipt-7", amount=FEE))
    tell(payment, Verdict.PAID)
    assert payment.evidence.receipt == "receipt-7"
    assert refund_of(payment, 2, FEE).status is S.PENDING


@pytest.mark.parametrize("late", ["callback", "answer"])
def test_a_receipt_that_comes_after_settling_is_kept(late) -> None:
    payment = payment_in(S.PENDING)
    tell(payment, Verdict.PAID)
    with pytest.raises(ReceiptMissingError):
        refund_of(payment, 2, FEE)
    if late == "callback":
        payment.apply_event(event(Verdict.PAID, "receipt-7", amount=FEE))
    else:
        tell(payment, Verdict.PAID, receipt="receipt-7")
    assert payment.evidence.receipt == "receipt-7"
    assert payment.status is S.PAID


def test_a_second_receipt_opens_a_case_and_replaces_nothing() -> None:
    payment = payment_in(S.PAID)
    outcome = payment.apply_event(event(Verdict.PAID, "receipt-2", amount=FEE))
    case = FinanceCaseRequired(payment.id, FinanceCaseReason.RECEIPT_CONFLICT)
    assert case in outcome.events
    assert payment.evidence.receipt == "receipt-1"


def test_a_false_first_message_does_not_hide_the_real_one() -> None:
    payment = payment_in(S.PENDING)
    payment.apply_event(event(Verdict.FAILED))
    real = payment.apply_event(event(Verdict.PAID, "receipt-1", amount=FEE))
    assert real.disposition is Disposition.RECORDED
    assert payment.evidence.receipt == "receipt-1"


def test_many_callbacks_ask_for_one_query() -> None:
    payment = payment_in(S.PENDING)
    asked = [
        due
        for number in range(1_000)
        for due in payment.apply_event(event(Verdict.PAID, f"receipt-{number}")).events
        if isinstance(due, StatusQueryDue)
    ]
    assert len(asked) == 1


def test_queries_of_one_payment_slow_down_and_then_stop() -> None:
    budget = QueryBudget(4, timedelta(seconds=10), timedelta(seconds=30), 5, timedelta(seconds=1))
    payment = payment_in(S.UNKNOWN)
    now, waits = NOW, []
    for number in range(4):
        assert payment.begin_query(UUID(int=number), now, [], budget, 0).decision.allowed
        if number < 3:
            early = payment.begin_query(UUID(int=99), now, [], budget, 0).decision
            assert (early.allowed, early.retry_at) == (False, payment.next_query_at)
        waits.append((payment.next_query_at - now).seconds)
        now = payment.next_query_at
    assert waits == [10, 20, 30, 30]
    spent = payment.begin_query(UUID(int=99), now, [], budget, 0)
    assert spent.decision.exhausted
    assert spent.events == (FinanceCaseRequired(payment.id, FinanceCaseReason.UNRESOLVED),)
    assert payment.renew_queries().events == (StatusQueryDue(payment.id),)
    assert payment.begin_query(UUID(int=99), now, [], budget, 0).decision.allowed


def test_all_payments_of_a_provider_share_one_limit() -> None:
    budget = QueryBudget(4, WAIT, WAIT, 2, timedelta(seconds=10))
    recent = [NOW - timedelta(seconds=s) for s in (3, 7, 10)]
    refused = payment_in(S.UNKNOWN).begin_query(UUID(int=1), NOW, recent, budget, 0).decision
    assert (refused.allowed, refused.exhausted) == (False, False)
    assert refused.retry_at == NOW + timedelta(seconds=3)
    later = payment_in(S.UNKNOWN).begin_query(UUID(int=1), refused.retry_at, recent, budget, 0)
    assert later.decision.allowed


def test_jitter_only_lengthens_a_wait() -> None:
    assert BUDGET.wait_after(1, 0) == timedelta(seconds=1)
    assert BUDGET.wait_after(1, 1) == timedelta(seconds=1.5)
    assert BUDGET.wait_after(10_000, 0) == BUDGET.longest_wait
    with pytest.raises(InvalidPaymentError):
        BUDGET.wait_after(1, 1.1)


@pytest.mark.parametrize("status", sorted(CLOSED_UNPAID))
def test_finance_can_accept_money_that_came_late(status) -> None:
    payment = payment_in(status)
    with pytest.raises(NothingHeldError):
        payment.accept_held_money(NOW)
    tell(payment, Verdict.PAID, receipt="receipt-1")
    assert payment.status is status
    payment.accept_held_money(NOW)
    assert payment.status is S.PAID
    assert payment.refundable == FEE


@pytest.mark.parametrize(("status", "left_as"), [(S.EXPIRED, S.EXPIRED), (S.UNKNOWN, S.FAILED)])
def test_finance_can_return_held_money_and_the_customer_can_pay_again(status, left_as) -> None:
    payment = payment_in(status)
    tell(payment, Verdict.PAID, kes("1"), "receipt-1")
    with pytest.raises(AmountDisputedError):
        payment.accept_held_money(NOW)
    refund = payment.return_held_money(UUID(int=2), "return-1", NOW).refund
    assert payment.return_held_money(UUID(int=3), "return-1", NOW).refund_id == refund.id
    with pytest.raises(RefundAlreadyRequestedError):
        payment.return_held_money(UUID(int=3), "return-2", NOW)
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=4), terms("key-2"), NOW, [payment])
    tell(refund, Verdict.PAID, kes("1"))
    payment.note_refund(refund)
    assert payment.status is left_as
    assert open_charge(UUID(int=4), terms("key-2"), NOW, [payment]).is_new


def test_money_returned_once_is_not_held_again_when_the_provider_repeats_itself() -> None:
    payment = payment_in(S.EXPIRED)
    tell(payment, Verdict.PAID, FEE, "receipt-1")
    refund = payment.return_held_money(UUID(int=2), "return-1", NOW).refund
    tell(refund, Verdict.PAID, FEE)
    payment.note_refund(refund)
    tell(payment, Verdict.PAID, FEE, "receipt-1")
    assert payment.held_money is None
    with pytest.raises(NothingHeldError):
        payment.return_held_money(UUID(int=3), "return-2", NOW)


def test_money_being_returned_can_neither_be_accepted_nor_settle() -> None:
    payment = payment_in(S.UNKNOWN)
    tell(payment, Verdict.PAID, kes("1"), "receipt-1")
    payment.return_held_money(UUID(int=2), "return-1", NOW)
    with pytest.raises(RefundAlreadyRequestedError):
        payment.accept_held_money(NOW)
    tell(payment, Verdict.PAID, FEE)
    assert payment.status is S.UNKNOWN


def test_a_refund_that_proves_paid_after_its_replacement_is_reported() -> None:
    payment = payment_in(S.PAID)
    first = refund_of(payment, 2, FEE)
    tell(first, Verdict.FAILED)
    payment.note_refund(first)
    give_back(payment, 3, FEE)
    tell(first, Verdict.PAID)
    first.accept_held_money(NOW)
    outcome = payment.note_refund(first)
    assert FinanceCaseRequired(payment.id, FinanceCaseReason.OVER_REFUNDED) in outcome.events


@pytest.mark.parametrize("changes", [{"refund_of": UUID(int=8)}, {"money": kes("60")}])
def test_a_refund_with_the_right_id_but_other_terms_is_refused(changes) -> None:
    payment = payment_in(S.PAID)
    refund = refund_of(payment, 2, kes("50"))
    impostor = Payment(refund.id, PaymentTerms(**{**vars(refund.terms), **changes}), NOW)
    tell(impostor, Verdict.PAID)
    with pytest.raises(NotRefundableError):
        payment.note_refund(impostor)
    assert payment.status is S.PAID


PAYBILL = PaymentMethod.MPESA_PAYBILL


def test_a_payer_may_use_paybill_while_a_prompt_is_stuck_but_only_once() -> None:
    prompt = payment_in(S.UNKNOWN)
    beside = open_charge(UUID(int=2), terms("key-2", method=PAYBILL), NOW, [prompt])
    assert beside.is_new
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=3), terms("key-3", method=PAYBILL), NOW, [prompt, beside.payment])
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=3), terms("key-3"), NOW, [prompt, beside.payment])


def test_an_unused_paybill_intent_waits_and_does_not_block_a_prompt() -> None:
    intent = payment_in(S.PENDING, method=PAYBILL)
    assert intent.stop_waiting(NOW + 100 * WAIT, WAIT).disposition is Disposition.IGNORED
    assert open_charge(UUID(int=2), terms("key-2"), NOW, [intent]).is_new
    intent.apply_event(event(Verdict.PAID, "receipt-1", "transfer-1", amount=FEE))
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2"), NOW, [intent])
    intent.stop_waiting(NOW + WAIT, WAIT)
    assert intent.status is S.UNKNOWN


def test_no_paybill_is_offered_once_a_callback_claims_payment() -> None:
    prompt = payment_in(S.PENDING)
    prompt.apply_event(event(Verdict.PAID, "receipt-1", amount=FEE))
    with pytest.raises(PromptUnresolvedError):
        open_charge(UUID(int=2), terms("key-2", method=PAYBILL), NOW, [prompt])


def test_a_second_transfer_with_the_same_reference_opens_a_case() -> None:
    intent = payment_in(S.PENDING, method=PAYBILL)
    intent.apply_event(event(Verdict.PAID, "receipt-1", "transfer-1", amount=FEE))
    tell(intent, Verdict.PAID, FEE, "receipt-1", prompt_reference="transfer-1")
    second = intent.apply_event(event(Verdict.PAID, "receipt-2", "transfer-2", amount=FEE))
    case = FinanceCaseRequired(intent.id, FinanceCaseReason.RECEIPT_CONFLICT)
    assert case in second.events


def test_paying_by_prompt_and_by_paybill_marks_the_later_one_for_refund() -> None:
    prompt = payment_in(S.UNKNOWN)
    transfer = payment_in(S.PAID, number=2, key="key-2", method=PAYBILL)
    assert flag_double_payments([prompt, transfer]) == ()
    tell(prompt, Verdict.PAID, answered_at=NOW + WAIT, receipt="receipt-2")
    case = FinanceCaseRequired(prompt.id, FinanceCaseReason.PAID_TWICE)
    assert flag_double_payments([prompt, transfer]) == (case,)
    assert flag_double_payments([prompt, transfer]) == ()
    assert prompt.refundable == FEE


@pytest.mark.parametrize("seed", range(40))
def test_money_conservation_property(seed) -> None:
    random = Random(seed)  # noqa: S311
    payment = payment_in(S.PENDING)
    arrived, returned = Decimal(0), Decimal(0)
    refunds: list[Payment] = []
    for number in range(2, 40):
        step = random.choice(["fail", "wait", "pay", "accept", "return", "refund", "settle"])
        try:
            if step == "pay":
                tell(payment, Verdict.PAID, FEE, "receipt-1")
                arrived = FEE.amount
            elif step == "fail":
                tell(payment, Verdict.FAILED)
            elif step == "wait":
                payment.stop_waiting(NOW + WAIT, WAIT)
            elif step == "accept":
                payment.accept_held_money(NOW)
            elif step == "return":
                refunds.append(
                    payment.return_held_money(UUID(int=number), f"r{number}", NOW).refund
                )
            elif step == "refund":
                refunds.append(refund_of(payment, number, kes(str(random.randint(1, 150)))))
            elif refunds:
                refund = random.choice(refunds)
                before = refund.status
                tell(refund, random.choice([Verdict.PAID, Verdict.FAILED]), refund.terms.money)
                if before is not S.PAID and refund.status is S.PAID:
                    returned += refund.terms.money.amount
                payment.note_refund(refund)
        except (
            NothingHeldError,
            NotRefundableError,
            RefundTooLargeError,
            RefundAlreadyRequestedError,
        ):
            pass
        held = payment.held_money.amount if payment.held_money else Decimal(0)
        settled = payment.status in {S.PAID, S.PARTIALLY_REFUNDED, S.REFUNDED}
        lines = [line for line in payment.refunds.values() if line.state is RefundState.PAID]
        sent_back = sum(line.money.amount for line in lines if not line.returns_held_money)
        recognised = (FEE.amount if settled else Decimal(0)) - sent_back
        if not any(line.returns_held_money for line in lines):
            assert arrived == recognised + held + returned
        assert returned <= arrived
