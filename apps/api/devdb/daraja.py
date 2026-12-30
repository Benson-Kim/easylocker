"""M-Pesa as it behaves on bad days, without a network. It answers the calls of the real adapter
and makes the callbacks, which a test sends, loses, repeats, delays or forges."""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from itertools import count
from typing import Any
from zoneinfo import ZoneInfo

import httpx2

ZONE = ZoneInfo("Africa/Nairobi")
PAID = "0"


@dataclass
class Fate:
    """How one prompt goes. `ends` is the code M-Pesa gives it, once `after` has passed. `reply` is
    what we hear when we ask for it."""

    ends: str = PAID
    reply: str = "accepted"
    after: timedelta = timedelta(seconds=10)
    query_says: str | None = None
    is_in_the_list: bool = True


@dataclass
class Prompt:
    reference: str
    account: str
    phone: str
    amount: str
    at: datetime
    fate: Fate
    receipt: str


@dataclass
class Line:
    receipt: str
    account: str
    amount: str
    at: datetime


@dataclass
class Reversal:
    reference: str
    original: str
    amount: str
    receipt: str
    says: str


@dataclass
class Payout:
    reference: str
    phone: str
    amount: str
    receipt: str
    says: str


@dataclass
class PretendDaraja:
    now: Callable[[], datetime]
    fates: list[Fate] = field(default_factory=list)
    prompts: list[Prompt] = field(default_factory=list)
    by_hand: list[Line] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)
    payouts: list[Payout] = field(default_factory=list)
    payout_fates: list[str] = field(default_factory=list)
    reversals: list[Reversal] = field(default_factory=list)
    reversal_fates: list[str] = field(default_factory=list)
    """What becomes of each: a result code, `refused` or `lost`."""
    is_down: bool = False
    list_is_down: bool = False
    query_is_down: bool = False
    page_size: int = 50
    _numbers: count = field(default_factory=lambda: count(1))  # type: ignore[type-arg]

    def client(self) -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(self.answer))

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        self.asked.append(path)
        if self.is_down:
            raise httpx2.ConnectError("no route", request=request)
        if path.startswith("/oauth/"):
            return httpx2.Response(200, json={"access_token": "t" * 28, "expires_in": "3599"})
        body = json.loads(request.content)
        if path == "/mpesa/stkpush/v1/processrequest":
            return self._prompt(body, request)
        if path == "/mpesa/stkpushquery/v1/query":
            return self._query(body, request)
        if path == "/mpesa/b2c/v3/paymentrequest":
            return self._pay_out(body, request)
        if path == "/mpesa/reversal/v1/request":
            return self._reverse(body, request)
        if path == "/pulltransactions/v1/query":
            return self._list(body, request)
        return httpx2.Response(404, json={"errorCode": "404.001.01", "errorMessage": "Not found"})

    def pay_by_hand(self, account: str, amount: object, *, is_listed: bool = True) -> bytes:
        """The confirmation that M-Pesa sends for it."""
        line = Line(self._receipt(), account, f"{amount}", self.now())
        if is_listed:
            self.by_hand.append(line)
        return confirmation(line.receipt, line.account, line.amount)

    def callback(self, prompt: Prompt | None = None) -> bytes:
        prompt = prompt or self.prompts[-1]
        return callback(prompt.reference, prompt.fate.ends, prompt.amount, prompt.receipt)

    def reversal_result(self, reversal: Reversal | None = None) -> bytes:
        return reversal_result(reversal or self.reversals[-1])

    def _reverse(self, body: Mapping[str, Any], request: httpx2.Request) -> httpx2.Response:
        """The same payment is never reversed twice. Only a whole one is tried here."""
        fate = self.reversal_fates.pop(0) if self.reversal_fates else PAID
        if fate == "refused":
            told = {"errorCode": "400.002.02", "errorMessage": "Bad Request"}
            return httpx2.Response(400, json=told)
        original, known = str(body["TransactionID"]), {line.receipt for line in self._lines()}
        done = {one.original for one in self.reversals if one.says == PAID}
        says = "R000001" if original in done else fate
        if original not in known:
            says = "R000002"
        number = next(self._numbers)
        reversal = Reversal(
            f"7619-{number}-1",
            original,
            str(body["Amount"]),
            self._receipt(),
            PAID if fate == "lost" else says,
        )
        self.reversals.append(reversal)
        if fate == "lost":
            raise httpx2.ReadTimeout("nothing came back", request=request)
        return httpx2.Response(
            200,
            json={
                "OriginatorConversationID": reversal.reference,
                "ConversationID": f"AG_20260105_{number:020d}",
                "ResponseCode": "0",
                "ResponseDescription": "Accept the service request successfully.",
            },
        )

    def _pay_out(self, body: Mapping[str, Any], request: httpx2.Request) -> httpx2.Response:
        fate = self.payout_fates.pop(0) if self.payout_fates else PAID
        reference = str(body["OriginatorConversationID"])
        if fate == "down":
            raise httpx2.ConnectError("no route", request=request)
        if fate == "refused":
            told = {"errorCode": "400.002.02", "errorMessage": "Bad Request"}
            return httpx2.Response(400, json=told)
        if reference in {one.reference for one in self.payouts}:
            told = {"errorCode": "500.002.1001", "errorMessage": "Duplicate"}
            return httpx2.Response(500, json=told)
        says = PAID if fate == "lost" else fate
        phone, amount = str(body["PartyB"]), str(body["Amount"])
        self.payouts.append(Payout(reference, phone, amount, self._receipt(), says))
        if fate == "lost":
            raise httpx2.ReadTimeout("nothing came back", request=request)
        return httpx2.Response(
            200, json={"OriginatorConversationID": reference, "ResponseCode": "0"}
        )

    def second_word(self, prompt: Prompt | None = None) -> bytes:
        """A paid prompt is also confirmed like a payment by hand, under the same receipt."""
        prompt = prompt or self.prompts[-1]
        return confirmation(prompt.receipt, prompt.account, f"{prompt.amount}.00")

    def _receipt(self) -> str:
        return f"TLS{next(self._numbers):07d}"

    def _prompt(self, body: Mapping[str, Any], request: httpx2.Request) -> httpx2.Response:
        fate = self.fates.pop(0) if self.fates else Fate()
        if fate.reply == "busy":
            told = {"errorCode": "500.001.1001", "errorMessage": "Unable to lock subscriber"}
            return httpx2.Response(500, json=told)
        if fate.reply == "bad gateway":
            return httpx2.Response(502, text="<html>Bad gateway</html>")
        number = next(self._numbers)
        prompt = Prompt(
            f"ws_CO_{number:024d}",
            str(body["AccountReference"]),
            str(body["PhoneNumber"]),
            str(body["Amount"]),
            self.now(),
            fate,
            self._receipt(),
        )
        self.prompts.append(prompt)
        if fate.reply == "lost":
            raise httpx2.ReadTimeout("nothing came back", request=request)
        return httpx2.Response(
            200,
            json={
                "MerchantRequestID": f"29115-{number}",
                "CheckoutRequestID": prompt.reference,
                "ResponseCode": "0",
                "ResponseDescription": "Success. Request accepted for processing",
                "CustomerMessage": "Success. Request accepted for processing",
            },
        )

    def _query(self, body: Mapping[str, Any], request: httpx2.Request) -> httpx2.Response:
        if self.query_is_down:
            raise httpx2.ReadTimeout("nothing came back", request=request)
        prompt = next(
            (one for one in self.prompts if one.reference == body["CheckoutRequestID"]), None
        )
        if prompt is None:
            told = {"errorCode": "500.001.1001", "errorMessage": "The transaction does not Exist"}
            return httpx2.Response(500, json=told)
        ended = self.now() >= prompt.at + prompt.fate.after
        code = prompt.fate.query_says or (prompt.fate.ends if ended else "4999")
        told = {"ResponseCode": "0", "CheckoutRequestID": prompt.reference, "ResultCode": code}
        return httpx2.Response(200, json=told)

    def _list(self, body: Mapping[str, Any], request: httpx2.Request) -> httpx2.Response:
        if self.list_is_down:
            return httpx2.Response(503, json={})
        begins, ends = (_moment(body[name]) for name in ("StartDate", "EndDate"))
        known = [line for line in self._lines() if begins <= line.at <= ends + timedelta(seconds=1)]
        offset = int(body["OffSetValue"])
        page = known[offset : offset + self.page_size]
        if not page:
            return httpx2.Response(200, json={"ResponseCode": "1001"})
        lines = [
            {
                "transactionId": line.receipt,
                "trxDate": line.at.isoformat(),
                "msisdn": 722000000,
                "sender": "MPESA",
                "transactiontype": "c2b-pay-bill-debit",
                "billreference": line.account,
                "amount": line.amount,
            }
            for line in page
        ]
        return httpx2.Response(200, json={"ResponseCode": "1000", "Response": [lines]})

    def _lines(self) -> list[Line]:
        paid = [
            Line(one.receipt, one.account, f"{one.amount}.0", one.at + one.fate.after)
            for one in self.prompts
            if one.fate.ends == PAID
            and one.fate.is_in_the_list
            and self.now() >= one.at + one.fate.after
        ]
        return sorted([*paid, *self.by_hand], key=lambda line: line.at)


def callback(reference: str, code: str, amount: str = "0", receipt: str = "") -> bytes:
    found: dict[str, Any] = {
        "MerchantRequestID": "29115-1",
        "CheckoutRequestID": reference,
        "ResultCode": int(code),
        "ResultDesc": "whatever it says today",
    }
    if code == PAID:
        found["CallbackMetadata"] = {
            "Item": [
                {"Name": "Amount", "Value": float(amount)},
                {"Name": "MpesaReceiptNumber", "Value": receipt},
                {"Name": "Balance"},
                {"Name": "TransactionDate", "Value": 20260105120000},
                {"Name": "PhoneNumber", "Value": 254712000999},
            ]
        }
    return json.dumps({"Body": {"stkCallback": found}}).encode()


def reversal_result(reversal: Reversal) -> bytes:
    code: int | str = int(reversal.says) if reversal.says.isdecimal() else reversal.says
    found: dict[str, Any] = {
        "ResultType": 0,
        "ResultCode": code,
        "ResultDesc": "whatever it says today",
        "OriginatorConversationID": reversal.reference,
        "ConversationID": "AG_20260105_00001",
        "TransactionID": reversal.receipt,
    }
    if reversal.says == PAID:
        found["ResultParameters"] = {
            "ResultParameter": [
                {"Key": "Amount", "Value": f"{reversal.amount}.00"},
                {"Key": "OriginalTransactionID", "Value": reversal.original},
                {"Key": "CreditPartyPublicName", "Value": "254712000999 - WANJIKU"},
            ]
        }
    return json.dumps({"Result": found}).encode()


def payout_result(payout: Payout) -> bytes:
    code: int | str = int(payout.says) if payout.says.isdecimal() else payout.says
    found: dict[str, Any] = {
        "ResultType": 0,
        "ResultCode": code,
        "OriginatorConversationID": payout.reference,
        "TransactionID": payout.receipt,
    }
    if payout.says == PAID:
        found["ResultParameters"] = {
            "ResultParameter": [
                {"Key": "TransactionAmount", "Value": int(payout.amount)},
                {"Key": "ReceiverPartyPublicName", "Value": f"{payout.phone} - MAMA MBOGA"},
            ]
        }
    return json.dumps({"Result": found}).encode()


def confirmation(receipt: str, account: str, amount: str) -> bytes:
    return json.dumps(
        {
            "TransactionType": "Pay Bill",
            "TransID": receipt,
            "TransTime": "20260105120000",
            "TransAmount": amount,
            "BusinessShortCode": "600100",
            "BillRefNumber": account,
            "OrgAccountBalance": "49197.00",
            "MSISDN": "2547 ***** 126",
            "FirstName": "WANJIKU",
        }
    ).encode()


def _moment(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=ZONE)
