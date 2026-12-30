"""M-Pesa through Safaricom's Daraja. What was read in its documentation and what is assumed until
the sandbox has shown it is listed in docs/adr/0023."""

import base64
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from threading import Lock
from types import MappingProxyType
from typing import Any
from zoneinfo import ZoneInfo

import httpx2

from app.features.payments.adapters.calls import NeverLeft, Replied, Reply, call, read_object
from app.features.payments.domain.errors import PaymentError
from app.features.payments.domain.money import Money
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptRefused,
    PromptReply,
    PromptUnanswered,
    ProviderEvent,
    QueryAsked,
    StatusAnswer,
    Verdict,
)
from app.features.payments.domain.reference import read_reference
from app.features.payments.domain.terms import Direction, PaymentMethod
from app.features.payments.ports import (
    Listed,
    ListUnavailable,
    PayoutRequest,
    PromptRequest,
    RefundRequest,
    StatusQuery,
    Transfer,
    UnreadableReport,
)
from app.shared.clock import Clock
from app.shared.secret import Secret

NAME = "mpesa"
LIVE = "https://api.safaricom.co.ke"
SANDBOX = "https://sandbox.safaricom.co.ke"
ZONE = ZoneInfo("Africa/Nairobi")
KES = "KES"
MAX_TEXT = 100
SENT_AS = "EasyLocker"

FOR_ONE_CALL = timedelta(seconds=8)
TOKEN_SPARE = timedelta(minutes=2)
STILL_ON_THE_PHONE = timedelta(minutes=3)
"""A payer can answer that long after a query has said that there was no answer."""
IN_THE_LIST_BY_THEN = {
    PaymentMethod.MPESA_STK: timedelta(hours=1),
    PaymentMethod.MPESA_PAYBILL: timedelta(hours=6),
}
"""A payment that is not in the provider's own list after that was never made. For one by hand we
have a receipt that somebody named, so it gets longer. Should it be listed later after all, the
sweep finds it."""
LIST_REACHES_BACK = timedelta(hours=47)
MOST_PAGES = 20
NO_LINES: tuple[object, ...] = ("[[]]", [[]], [])
FOR_THE_LIST = timedelta(seconds=10)

OK = "0"
UNDER_WAY = "4999"
ENDED: Mapping[str, tuple[Verdict, Because]] = MappingProxyType(
    {
        "1": (Verdict.FAILED, Because.NOT_ENOUGH_MONEY),
        "3": (Verdict.FAILED, Because.OVER_A_LIMIT),
        "4": (Verdict.FAILED, Because.OVER_A_LIMIT),
        "8": (Verdict.FAILED, Because.OVER_A_LIMIT),
        "17": (Verdict.FAILED, Because.TOO_SOON_AGAIN),
        "1019": (Verdict.EXPIRED, Because.NOT_ANSWERED),
        "1032": (Verdict.CANCELLED, Because.CANCELLED_BY_PAYER),
        "1037": (Verdict.EXPIRED, Because.PHONE_NOT_REACHED),
        "2001": (Verdict.FAILED, Because.WRONG_PIN),
    }
)
"""How a prompt ended. A code that is not here is no answer: it never frees a payer to be asked
again."""
NOT_REVERSED = frozenset({"1", "11", "21", "2001", "2006", "2028", "8006", "R000002"})
"""No money left our account. R000001 is not here: it says that the payment was reversed before,
and then a person has to find out by whom."""
LEAST_PAYOUT, MOST_PAYOUT = Decimal(10), Decimal(250_000)
NOT_PAID_OUT = frozenset(
    {"1", "2", "3", "4", "8", "11", "21", "2001", "2006", "2028", "2040", "8006", "SFC_IC0003"}
)
NO_REFUND_BEGAN = ("400.", "401.", "404.")
REFUSED_BEFORE_ANYTHING = ("400.", "401.", "404.", "500.001.1001", "500.003.")


@dataclass(frozen=True)
class DarajaAccount:
    """Everything that belongs to one PayBill. It comes from the environment only."""

    url: str
    shortcode: str
    consumer_key: Secret
    consumer_secret: Secret
    passkey: Secret
    report_url: Secret
    initiator: str | None = None
    security_credential: Secret | None = None
    """Both are needed to send money back, and neither to take it."""
    payout_shortcode: str | None = None
    """The one that sends money. It can be another than the one that takes it."""


class Daraja:
    name = NAME

    def __init__(self, client: httpx2.Client, account: DarajaAccount, clock: Clock) -> None:
        self._client = client
        self._account = account
        self._clock = clock
        self._token: tuple[Secret, datetime] | None = None
        self._token_lock = Lock()

    def request_prompt(self, request: PromptRequest) -> PromptReply:
        phone = (request.payer_phone or "").removeprefix("+")
        content = {
            **self._signed(),
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(request.money.amount),
            "PartyA": phone,
            "PartyB": self._account.shortcode,
            "PhoneNumber": phone,
            "CallBackURL": f"{self._account.report_url.reveal()}/prompt",
            "AccountReference": request.account_reference or SENT_AS,
            "TransactionDesc": SENT_AS,
        }
        reply = self._post("/mpesa/stkpush/v1/processrequest", content)
        if isinstance(reply, NeverLeft):
            return PromptRefused(Because.PROVIDER_DOWN)
        if not isinstance(reply, Replied):
            return PromptUnanswered()
        reference = _text(reply.body, "CheckoutRequestID")
        if _text(reply.body, "ResponseCode") == OK and reference:
            return PromptAccepted(reference)
        if _text(reply.body, "errorCode").startswith(REFUSED_BEFORE_ANYTHING):
            is_ours = _text(reply.body, "errorCode").startswith("400.")
            return PromptRefused(Because.NOT_SAID if is_ours else Because.PROVIDER_DOWN)
        return PromptUnanswered()

    @property
    def can_refund(self) -> bool:
        return self._account.initiator is not None and self._account.security_credential is not None

    def request_refund(self, request: RefundRequest) -> PromptReply:
        """A reversal of the whole payment. It goes to whoever paid: the receipt says who."""
        account = self._account
        if account.initiator is None or account.security_credential is None:
            return PromptRefused(Because.NOT_SAID)
        report_url = f"{account.report_url.reveal()}/refund"
        content = {
            "Initiator": account.initiator,
            "SecurityCredential": account.security_credential.reveal(),
            "CommandID": "TransactionReversal",
            "TransactionID": request.original_receipt,
            "Amount": int(request.money.amount),
            "ReceiverParty": account.shortcode,
            "RecieverIdentifierType": "11",
            "ResultURL": report_url,
            "QueueTimeOutURL": report_url,
            "Remarks": SENT_AS,
            "Occasion": SENT_AS,
        }
        reply = self._post("/mpesa/reversal/v1/request", content)
        if isinstance(reply, NeverLeft):
            return PromptRefused(Because.PROVIDER_DOWN)
        if not isinstance(reply, Replied):
            return PromptUnanswered()
        reference = _text(reply.body, "OriginatorConversationID")
        if _text(reply.body, "ResponseCode") == OK and reference:
            return PromptAccepted(reference)
        if _text(reply.body, "errorCode").startswith(NO_REFUND_BEGAN):
            return PromptRefused(Because.NOT_SAID)
        return PromptUnanswered()

    def can_pay_out(self, money: Money) -> bool:
        is_set_up = self.can_refund and self._account.payout_shortcode is not None
        fits = LEAST_PAYOUT <= money.amount <= MOST_PAYOUT and money.is_whole()
        return is_set_up and fits and money.currency == KES

    def request_payout(self, request: PayoutRequest) -> PromptReply:
        """To a registered number only. M-Pesa refuses a reference that it had before, so nobody is
        paid twice."""
        account = self._account
        if account.security_credential is None or account.payout_shortcode is None:
            return PromptRefused(Because.NOT_SAID)
        report_url = f"{account.report_url.reveal()}/payout"
        content = {
            "OriginatorConversationID": request.reference,
            "InitiatorName": account.initiator,
            "SecurityCredential": account.security_credential.reveal(),
            "CommandID": "BusinessPayment",
            "Amount": int(request.money.amount),
            "PartyA": account.payout_shortcode,
            "PartyB": request.phone.removeprefix("+"),
            "Remarks": SENT_AS,
            "QueueTimeOutURL": report_url,
            "ResultURL": report_url,
            "Occassion": SENT_AS,
        }
        reply = self._post("/mpesa/b2c/v3/paymentrequest", content)
        if isinstance(reply, NeverLeft):
            return PromptRefused(Because.PROVIDER_DOWN)
        if not isinstance(reply, Replied):
            return PromptUnanswered()
        if _text(reply.body, "ResponseCode") == OK:
            return PromptAccepted(request.reference)
        if _text(reply.body, "errorCode").startswith(NO_REFUND_BEGAN):
            return PromptRefused(Because.NOT_SAID)
        return PromptUnanswered()

    def query_status(self, query: StatusQuery) -> StatusAnswer | QueryAsked:
        if query.direction is Direction.OUT:
            return self._undecided(query)
        age = self._clock.now() - (query.begun_at or self._clock.now())
        prompted = self._prompt_ended(query, age)
        if prompted is not None and prompted.verdict is not Verdict.PAID and not query.receipt:
            return prompted
        listed = self._received(query)
        if isinstance(listed, Listed):
            reference = query.prompt_reference or f"listed:{query.payment_id}"
            return self._answer(
                query, Verdict.PAID, reference, amount=listed.money, receipt=listed.receipt
            )
        if prompted is not None and prompted.verdict is Verdict.PAID:
            return prompted
        by_then = IN_THE_LIST_BY_THEN[query.method]
        if listed is None and by_then <= age <= LIST_REACHES_BACK:
            verdict, because = (
                (prompted.verdict, prompted.because)
                if prompted is not None
                else (Verdict.EXPIRED, Because.NOT_SAID)
            )
            reference = query.prompt_reference or f"listed:{query.payment_id}"
            return self._answer(query, verdict, reference, because=because, denies_report=True)
        return self._undecided(query)

    def received_since(self, moment: datetime) -> Sequence[Listed]:
        return list(self._list_since(moment))

    def read_prompt_report(self, body: bytes) -> ProviderEvent:
        found = _object(_object(read_object(body).get("Body")).get("stkCallback"))
        reference, code = _text(found, "CheckoutRequestID"), _text(found, "ResultCode")
        if not reference or not code:
            raise UnreadableReport
        now = self._clock.now()
        if code != OK:
            verdict = ENDED.get(code, (Verdict.UNDECIDED, None))[0]
            return ProviderEvent(NAME, reference, verdict, now)
        items = _object(found.get("CallbackMetadata")).get("Item")
        facts = {
            _text(item, "Name"): _text(item, "Value")
            for item in (items if isinstance(items, list) else [])
            if isinstance(item, dict)
        }
        amount = _money(facts.get("Amount", ""))
        receipt = facts.get("MpesaReceiptNumber") or None
        return ProviderEvent(NAME, reference, Verdict.PAID, now, amount, receipt)

    def read_refund_report(self, body: bytes) -> ProviderEvent:
        return self._result(body, NOT_REVERSED, "Amount")

    def read_payout_report(self, body: bytes) -> ProviderEvent:
        return self._result(body, NOT_PAID_OUT, "TransactionAmount")

    def _result(self, body: bytes, never_left: frozenset[str], amount: str) -> ProviderEvent:
        """A code that we do not know decides nothing: a person looks in the portal."""
        found = _object(read_object(body).get("Result"))
        reference = _text(found, "OriginatorConversationID")
        code = _text(found, "ResultCode")
        if not reference or not code:
            raise UnreadableReport
        now = self._clock.now()
        if code != OK:
            verdict = Verdict.FAILED if code in never_left else Verdict.UNDECIDED
            return ProviderEvent(NAME, reference, verdict, now)
        items = _object(found.get("ResultParameters")).get("ResultParameter")
        facts = {
            _text(item, "Key"): _text(item, "Value")
            for item in (items if isinstance(items, list) else [])
            if isinstance(item, dict)
        }
        receipt = _text(found, "TransactionID") or None
        return ProviderEvent(
            NAME, reference, Verdict.PAID, now, _money(facts.get(amount, "")), receipt
        )

    def read_transfer_report(self, body: bytes) -> Transfer:
        found = read_object(body)
        receipt, amount = _text(found, "TransID"), _money(_text(found, "TransAmount"))
        if not receipt or amount is None or amount.is_zero():
            raise UnreadableReport
        return Transfer(NAME, receipt, amount, _text(found, "BillRefNumber"), self._clock.now())

    def _prompt_ended(self, query: StatusQuery, age: timedelta) -> StatusAnswer | None:
        """What the query for prompts says. It names no receipt and no amount."""
        reference = query.prompt_reference
        if query.method is not PaymentMethod.MPESA_STK or not reference:
            return None
        content = {**self._signed(), "CheckoutRequestID": reference}
        reply = self._post("/mpesa/stkpushquery/v1/query", content)
        if not isinstance(reply, Replied):
            return None
        code = _text(reply.body, "ResultCode")
        if code == OK:
            return self._answer(query, Verdict.PAID, reference)
        if code not in ENDED:
            return None
        verdict, because = ENDED[code]
        if verdict is Verdict.EXPIRED and age < STILL_ON_THE_PHONE:
            return None
        return self._answer(query, verdict, reference, because=because)

    def _received(self, query: StatusQuery) -> "Listed | _Unknown | None":
        """Looks in the provider's list, by the receipt when a callback named one. The account has
        to be ours either way, so that a receipt of somebody else pays nothing."""
        since = query.begun_at or self._clock.now()
        try:
            for line in self._list_since(since - timedelta(minutes=5)):
                is_ours = query.account_reference in (line.typed, read_reference(line.typed))
                is_meant = query.receipt in (None, line.receipt)
                if is_ours and is_meant and line.receipt not in query.not_receipts:
                    return line
        except ListUnavailable:
            return UNKNOWN
        return None

    def _list_since(self, since: datetime) -> Iterator[Listed]:
        now = self._clock.now()
        begins = max(since, now - LIST_REACHES_BACK)
        offset, ends_at = 0, time.monotonic() + FOR_THE_LIST.total_seconds()
        for _ in range(MOST_PAGES):
            if time.monotonic() > ends_at:
                raise ListUnavailable
            content = {
                "ShortCode": self._account.shortcode,
                "StartDate": f"{begins.astimezone(ZONE):%Y-%m-%d %H:%M:%S}",
                "EndDate": f"{now.astimezone(ZONE):%Y-%m-%d %H:%M:%S}",
                "OffSetValue": str(offset),
            }
            reply = self._post("/pulltransactions/v1/query", content)
            if not isinstance(reply, Replied) or reply.status_code != 200:
                raise ListUnavailable
            code = _text(reply.body, "ResponseCode")
            if code == "1001":
                return
            if reply.body.get("Transaction") in NO_LINES:
                return
            pages = reply.body.get("Response")
            if code != "1000" or not isinstance(pages, list):
                raise ListUnavailable
            lines = [
                line
                for page in pages
                for line in (page if isinstance(page, list) else [page])
                if isinstance(line, dict)
            ]
            if not lines:
                return
            for line in lines:
                amount = _money(_text(line, "amount"))
                if amount is not None:
                    yield Listed(
                        NAME,
                        _text(line, "transactionId"),
                        amount,
                        _text(line, "billreference"),
                        _moment(_text(line, "trxDate")),
                    )
            offset += len(lines)
        raise ListUnavailable

    def _signed(self) -> Mapping[str, str]:
        moment = f"{self._clock.now().astimezone(ZONE):%Y%m%d%H%M%S}"
        account = self._account
        password = f"{account.shortcode}{account.passkey.reveal()}{moment}"
        return {
            "BusinessShortCode": account.shortcode,
            "Password": base64.b64encode(password.encode()).decode(),
            "Timestamp": moment,
        }

    def _post(self, path: str, content: Mapping[str, Any]) -> Reply:
        """NeverLeft also when we got no token: then nothing was asked."""
        token = self._fresh_token()
        if token is None:
            return NeverLeft()
        headers = {"Authorization": f"Bearer {token.reveal()}"}
        url = f"{self._account.url}{path}"
        reply = call(
            self._client, "POST", url, headers=headers, timeout=FOR_ONE_CALL, content=content
        )
        if isinstance(reply, Replied) and _text(reply.body, "errorCode") == "404.001.03":
            self._token = None
        return reply

    def _fresh_token(self) -> Secret | None:
        with self._token_lock:
            now = self._clock.now()
            if self._token is not None and now < self._token[1]:
                return self._token[0]
            account = self._account
            pair = f"{account.consumer_key.reveal()}:{account.consumer_secret.reveal()}"
            reply = call(
                self._client,
                "GET",
                f"{account.url}/oauth/v1/generate?grant_type=client_credentials",
                headers={"Authorization": f"Basic {base64.b64encode(pair.encode()).decode()}"},
                timeout=FOR_ONE_CALL,
            )
            body = reply.body if isinstance(reply, Replied) else {}
            token, lasts = _text(body, "access_token"), _text(body, "expires_in")
            if not token:
                return None
            seconds = int(lasts) if lasts.isdecimal() and len(lasts) < 6 else 0
            ends_at = now + max(timedelta(seconds=seconds) - TOKEN_SPARE, timedelta(0))
            self._token = (Secret(token), ends_at)
            return self._token[0]

    def _answer(
        self,
        query: StatusQuery,
        verdict: Verdict,
        reference: str,
        *,
        amount: Money | None = None,
        receipt: str | None = None,
        because: Because | None = None,
        denies_report: bool = False,
    ) -> StatusAnswer:
        return StatusAnswer(
            query.query_id,
            query.payment_id,
            NAME,
            verdict,
            self._clock.now(),
            reference,
            amount,
            receipt,
            because,
            denies_report,
        )

    def _undecided(self, query: StatusQuery) -> StatusAnswer:
        return StatusAnswer(
            query.query_id, query.payment_id, NAME, Verdict.UNDECIDED, self._clock.now()
        )


class _Unknown:
    """The list could not be read, which says nothing about what is in it."""


UNKNOWN = _Unknown()


def _object(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, dict) else {}


def _text(source: Mapping[str, Any], name: str) -> str:
    """Numbers and texts are used for the same thing, sometimes in one message."""
    value = source.get(name)
    return value.strip()[:MAX_TEXT] if isinstance(value, str) else ""


def _money(text: str) -> Money | None:
    try:
        return Money(Decimal(text), KES)
    except (InvalidOperation, PaymentError):
        return None


def _moment(text: str) -> datetime | None:
    """For people to compare. Nothing is decided by it, because its form is not certain."""
    try:
        found = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return found if found.tzinfo else found.replace(tzinfo=ZONE)
