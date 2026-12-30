"""What the adapter sends, and how it reads the answers that M-Pesa is known to give."""

import base64
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

import httpx2
import pytest
from devdb.callers import TEST_KEYS
from devdb.clock import FrozenClock
from devdb.daraja import Fate, PretendDaraja, callback, confirmation

from app.features.payments.adapters.chosen import NoMoneyCanComeError, provider_from
from app.features.payments.adapters.daraja import SANDBOX, Daraja, DarajaAccount
from app.features.payments.adapters.pretend import PretendTill
from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptRefused,
    PromptUnanswered,
    Verdict,
)
from app.features.payments.domain.terms import Direction, PaymentMethod
from app.features.payments.ports import PromptRequest, StatusQuery, UnreadableReport
from app.shared.secret import Secret
from app.shared.settings import PaymentSettings

FEE = Money(Decimal("20.00"), "KES")
ACCOUNT = "1234567890"
STARTS = datetime(2026, 1, 5, 21, 30, tzinfo=timezone.utc)


def account() -> DarajaAccount:
    keys = (Secret("a-key"), Secret("a-secret"), Secret("a-passkey"))
    return DarajaAccount(SANDBOX, "600100", *keys, Secret("https://api.example.test/r/s"))


class Bench:
    def __init__(self, *fates: Fate) -> None:
        self.clock = FrozenClock(STARTS)
        self.daraja = PretendDaraja(self.clock.now, list(fates))
        self.adapter = Daraja(self.daraja.client(), account(), self.clock)

    def prompt(self):
        return self.adapter.request_prompt(
            PromptRequest(
                UUID(int=1), "key", FEE, PaymentMethod.MPESA_STK, "+254712000999", ACCOUNT
            )
        )

    def query(self, **changes):
        fields = {
            "query_id": UUID(int=2),
            "payment_id": UUID(int=1),
            "idempotency_key": "key",
            "direction": Direction.IN,
            "method": PaymentMethod.MPESA_STK,
            "prompt_reference": self.daraja.prompts[-1].reference if self.daraja.prompts else None,
            "receipt": None,
            "account_reference": ACCOUNT,
            "money": FEE,
            "begun_at": STARTS,
        }
        return self.adapter.query_status(StatusQuery(**{**fields, **changes}))

    def later(self, **time) -> "Bench":
        self.clock.advance(timedelta(**time))
        return self


def test_a_prompt_is_signed_with_the_time_in_nairobi() -> None:
    seen = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.startswith("/oauth"):
            seen.append(request.headers["Authorization"])
            return httpx2.Response(200, json={"access_token": "abc", "expires_in": 3599})
        seen.append(json.loads(request.content))
        return httpx2.Response(200, json={"ResponseCode": "0", "CheckoutRequestID": "ws_1"})

    client = httpx2.Client(transport=httpx2.MockTransport(answer))
    adapter = Daraja(client, account(), FrozenClock(STARTS))
    request = PromptRequest(
        UUID(int=1), "key", FEE, PaymentMethod.MPESA_STK, "+254712000999", ACCOUNT
    )
    assert adapter.request_prompt(request) == PromptAccepted("ws_1")
    adapter.request_prompt(request)
    token, sent, _ = seen
    assert token == f"Basic {base64.b64encode(b'a-key:a-secret').decode()}"
    assert sent["Timestamp"] == "20260106003000"
    assert base64.b64decode(sent["Password"]) == b"600100a-passkey20260106003000"
    assert (sent["Amount"], sent["PhoneNumber"], sent["AccountReference"]) == (
        20,
        "254712000999",
        ACCOUNT,
    )
    assert sent["CallBackURL"] == "https://api.example.test/r/s/prompt"
    assert len(sent["TransactionDesc"]) <= 13
    assert len(sent["AccountReference"]) <= 12


@pytest.mark.parametrize(
    ("fate", "reply"),
    [
        (Fate(), PromptAccepted),
        (Fate(reply="busy"), PromptRefused),
        (Fate(reply="lost"), PromptUnanswered),
        (Fate(reply="bad gateway"), PromptUnanswered),
    ],
)
def test_only_a_sure_no_is_a_no(fate, reply) -> None:
    assert isinstance(Bench(fate).prompt(), reply)


def test_without_a_connection_or_a_token_nothing_was_sent() -> None:
    bench = Bench()
    bench.daraja.is_down = True
    assert bench.prompt() == PromptRefused(Because.PROVIDER_DOWN)


@pytest.mark.parametrize("code", ["4999", "9999", "26", "SFC_IC0003", "", "-1"])
def test_a_code_that_nobody_knows_ends_nothing(code) -> None:
    bench = Bench(Fate(query_says=code or " ", is_in_the_list=False))
    bench.prompt()
    assert bench.later(minutes=10).query().verdict is Verdict.UNDECIDED


def test_the_error_for_an_unknown_prompt_is_no_answer_either() -> None:
    """It comes now and then for prompts that exist."""
    bench = Bench()
    assert bench.query(prompt_reference="ws_other").verdict is Verdict.UNDECIDED


def test_a_phone_that_did_not_answer_may_still_do_so_for_a_while() -> None:
    bench = Bench(Fate(ends="1037"))
    bench.prompt()
    assert bench.later(minutes=1).query().verdict is Verdict.UNDECIDED
    ended = bench.later(minutes=3).query()
    assert (ended.verdict, ended.because) == (Verdict.EXPIRED, Because.PHONE_NOT_REACHED)


def test_a_payment_brings_its_receipt_and_amount_from_the_list() -> None:
    bench = Bench()
    bench.prompt()
    paid = bench.later(minutes=1).query()
    assert (paid.verdict, paid.amount) == (Verdict.PAID, FEE)
    assert paid.receipt == bench.daraja.prompts[0].receipt


def test_paid_counts_when_the_list_cannot_be_read() -> None:
    bench = Bench()
    bench.daraja.list_is_down = True
    bench.prompt()
    paid = bench.later(minutes=1).query()
    assert (paid.verdict, paid.amount, paid.receipt) == (Verdict.PAID, None, None)


def test_an_unreadable_list_is_never_a_no() -> None:
    bench = Bench(Fate(reply="lost", is_in_the_list=False))
    bench.prompt()
    bench.daraja.list_is_down = True
    assert bench.later(hours=5).query(prompt_reference=None).verdict is Verdict.UNDECIDED
    bench.daraja.list_is_down = False
    assert bench.query(prompt_reference=None).verdict is Verdict.EXPIRED
    assert bench.later(hours=48).query(prompt_reference=None).verdict is Verdict.UNDECIDED


def test_the_list_is_read_to_its_end() -> None:
    bench = Bench()
    bench.daraja.page_size = 3
    for number in range(8):
        bench.daraja.pay_by_hand(f"200000000{number}", "5.00")
    bench.daraja.pay_by_hand(ACCOUNT, "20.00")
    receipt = bench.daraja.by_hand[-1].receipt
    found = bench.query(method=PaymentMethod.MPESA_PAYBILL, receipt=receipt)
    assert (found.verdict, found.receipt) == (Verdict.PAID, receipt)
    taken = bench.query(
        method=PaymentMethod.MPESA_PAYBILL, receipt=receipt, not_receipts=frozenset({receipt})
    )
    assert taken.verdict is Verdict.UNDECIDED


def test_a_receipt_with_another_account_is_not_ours() -> None:
    bench = Bench()
    bench.daraja.pay_by_hand("2000000001", "20.00")
    receipt = bench.daraja.by_hand[-1].receipt
    found = bench.query(method=PaymentMethod.MPESA_PAYBILL, receipt=receipt)
    assert found.verdict is Verdict.UNDECIDED


def test_a_report_is_read_by_name_and_holds_no_phone() -> None:
    event = Bench().adapter.read_prompt_report(callback("ws_1", "0", "20", "TLS1"))
    assert (event.verdict, event.amount, event.receipt) == (Verdict.PAID, FEE, "TLS1")
    assert "254712" not in repr(vars(event))
    transfer = Bench().adapter.read_transfer_report(confirmation("TLS2", " 12345 ", "20.00"))
    assert (transfer.receipt, transfer.typed, transfer.money) == ("TLS2", "12345", FEE)
    assert "TLS2" not in repr(transfer)


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"[]",
        b"{}",
        b'"x"',
        b"\xff\xfe",
        b'{"Body": null}',
        b'{"Body": {"stkCallback": {"ResultCode": 0}}}',
        b'{"Body": {"stkCallback": {"CheckoutRequestID": 7}}}',
        b"[" * 60_000,
    ],
)
def test_what_is_no_report_is_not_guessed_at(body) -> None:
    for read in (Bench().adapter.read_prompt_report, Bench().adapter.read_transfer_report):
        with pytest.raises(UnreadableReport):
            read(body)


@pytest.mark.parametrize("amount", ["-1", "NaN", "Infinity", "1e30", "0", "ten", "", "1.234"])
def test_an_amount_that_is_none_is_not_taken(amount) -> None:
    with pytest.raises(UnreadableReport):
        Bench().adapter.read_transfer_report(confirmation("TLS2", ACCOUNT, amount))


def settings(**changes) -> PaymentSettings:
    base = {
        "database_url": "postgresql+psycopg://app@localhost/app",
        "environment": "production",
        "payment_provider": "mpesa",
        "payment_report_secret": "r" * 40,
        "payment_reports_from": "196.201.214.0/24",
        "public_api_url": "https://api.example.test",
        "mpesa_shortcode": "600100",
        "mpesa_consumer_key": "a",
        "mpesa_consumer_secret": "b",
        "mpesa_passkey": "c",
    }
    return PaymentSettings(_env_file=None, **{**TEST_KEYS, **base, **changes})


def test_everything_there_makes_a_till() -> None:
    assert provider_from(settings(), FrozenClock()).name == "mpesa"


@pytest.mark.parametrize(
    ("missing", "named"),
    [
        ({"payment_provider": None}, "PAYMENT_PROVIDER"),
        ({"payment_provider": "pretend"}, "pretend"),
        ({"mpesa_passkey": None}, "MPESA_PASSKEY"),
        ({"payment_report_secret": None}, "PAYMENT_REPORT_SECRET"),
        ({"payment_reports_from": ""}, "PAYMENT_REPORTS_FROM"),
        ({"public_api_url": "http://api.example.test"}, "PUBLIC_API_URL"),
        ({"public_api_url": "https://mpesa.example.test"}, "callback address"),
    ],
)
def test_what_is_missing_is_named_and_nobody_starts_without_it(missing, named) -> None:
    with pytest.raises(NoMoneyCanComeError, match=named) as refused:
        provider_from(settings(**missing), FrozenClock())
    assert "r" * 40 not in str(refused.value)


def test_a_developer_needs_nothing() -> None:
    names = ("payment_provider", "payment_report_secret", "public_api_url", "mpesa_passkey")
    bare = settings(environment="local", **dict.fromkeys(names))
    assert isinstance(provider_from(bare, FrozenClock()), PretendTill)


@pytest.mark.parametrize(
    ("ending", "verdict", "because"),
    [
        ("99", Verdict.PAID, None),
        ("01", Verdict.CANCELLED, Because.CANCELLED_BY_PAYER),
        ("02", Verdict.FAILED, Because.WRONG_PIN),
        ("05", Verdict.UNDECIDED, None),
    ],
)
def test_the_pretend_till_ends_as_the_phone_says(ending, verdict, because) -> None:
    clock = FrozenClock(STARTS)
    till = PretendTill(clock)
    reply = till.request_prompt(
        PromptRequest(UUID(int=1), "key", FEE, PaymentMethod.MPESA_STK, f"+2547120009{ending}")
    )
    assert isinstance(reply, PromptAccepted)
    query = StatusQuery(
        UUID(int=2),
        UUID(int=1),
        "key",
        Direction.IN,
        PaymentMethod.MPESA_STK,
        reply.prompt_reference,
        None,
        ACCOUNT,
        FEE,
        STARTS,
    )
    assert till.query_status(query).verdict is Verdict.UNDECIDED
    clock.advance(timedelta(seconds=9))
    answer = till.query_status(query)
    assert (answer.verdict, answer.because) == (verdict, because)
