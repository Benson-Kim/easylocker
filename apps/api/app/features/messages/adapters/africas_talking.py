"""Africa's Talking, https://developers.africastalking.com/docs/sms. It names each message itself
and offers no way to ask for a report, so a message whose answer was lost stays unknown."""

from collections.abc import Mapping, Sequence
from datetime import timedelta
from types import MappingProxyType
from typing import Any
from urllib.parse import parse_qs

import httpx2

from app.features.messages.adapters.calls import Replied, call, refusal_of
from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import Accepted, Answer, NoAnswer, Refused, Report
from app.features.messages.ports import Sms, UnreadableReport
from app.shared.secret import Secret

NAME = "africastalking"
LIVE = "https://api.africastalking.com/version1/messaging"
SANDBOX = "https://api.sandbox.africastalking.com/version1/messaging"
SERVED = ("+254",)
TAKEN = frozenset({100, 101, 102})
MAX_REFERENCE = 200

REFUSALS: Mapping[int, Failure] = MappingProxyType(
    {
        401: Failure.NOT_ALLOWED,
        402: Failure.NOT_ALLOWED,
        403: Failure.WRONG_NUMBER,
        404: Failure.WRONG_NUMBER,
        405: Failure.NO_CREDIT,
        406: Failure.BLOCKED,
        407: Failure.NO_ROUTE,
        409: Failure.BLOCKED,
        500: Failure.PROVIDER_FAULT,
        501: Failure.PROVIDER_FAULT,
        502: Failure.NOT_ALLOWED,
    }
)
UNDELIVERED = frozenset({"Failed", "Rejected", "Expired", "AbsentSubscriber"})
NOT_FINAL = frozenset({"Sent", "Submitted", "Buffered"})
REASONS: Mapping[str, Failure] = MappingProxyType(
    {
        "AbsentSubscriber": Failure.PHONE_OFF,
        "Expired": Failure.PHONE_OFF,
        "UserDoesNotExist": Failure.WRONG_NUMBER,
        "UserIsInactive": Failure.WRONG_NUMBER,
        "UserInactive": Failure.WRONG_NUMBER,
        "UserAccountSuspended": Failure.WRONG_NUMBER,
        "UserInBlackList": Failure.BLOCKED,
        "UserInBlacklist": Failure.BLOCKED,
        "NotNetworkSubcriber": Failure.NO_ROUTE,
        "NotNetworkSubscriber": Failure.NO_ROUTE,
    }
)


class AfricasTalking:
    name = NAME
    names_attempts_itself = True
    can_be_asked = False

    def __init__(
        self,
        client: httpx2.Client,
        *,
        username: str,
        api_key: Secret,
        sender: str | None,
    ) -> None:
        self._client = client
        self._username = username
        self._api_key = api_key
        self._sender = sender
        self._url = SANDBOX if username == "sandbox" else LIVE

    def serves(self, phone: Secret) -> bool:
        return phone.reveal().startswith(SERVED)

    def send(self, sms: Sms, timeout: timedelta) -> Answer:
        form = {
            "username": self._username,
            "to": sms.to.reveal(),
            "message": sms.text.reveal(),
            "bulkSMSMode": "1",
        }
        if self._sender:
            form["from"] = self._sender
        headers = {"apiKey": self._api_key.reveal(), "Accept": "application/json"}
        reply = call(self._client, "POST", self._url, headers=headers, timeout=timeout, data=form)
        return _answer(reply) if isinstance(reply, Replied) else reply

    def ask(self, reference: str, timeout: timedelta) -> Report | None:
        return None

    def read(self, body: bytes, signature: str | None) -> Sequence[Report]:
        try:
            form = parse_qs(body.decode(), strict_parsing=True, max_num_fields=20)
        except ValueError:
            raise UnreadableReport from None
        reference, status = _first(form, "id"), _first(form, "status")
        if not reference or len(reference) > MAX_REFERENCE:
            raise UnreadableReport
        if status == "Success":
            return [Report(reference)]
        if status in NOT_FINAL:
            return []
        if status not in UNDELIVERED:
            raise UnreadableReport
        reason = _first(form, "failureReason")
        because = REASONS.get(reason) or REASONS.get(status) or Failure.NOT_SAID
        return [Report(reference, because)]


def _first(form: Mapping[str, Sequence[str]], name: str) -> str:
    return next(iter(form.get(name, ())), "")


def _answer(reply: Replied) -> Answer:
    refused = refusal_of(reply.status_code)
    if refused is not None:
        return refused
    data = _dict(_dict(reply.body).get("SMSMessageData"))
    recipients = data.get("Recipients")
    if not isinstance(recipients, list):
        return NoAnswer()
    if not recipients:
        return Refused(Failure.NOT_ALLOWED)
    entry = _dict(recipients[0])
    code, reference = entry.get("statusCode"), entry.get("messageId")
    if code in TAKEN:
        usable = isinstance(reference, str) and 0 < len(reference) <= MAX_REFERENCE
        return Accepted(reference if usable and reference != "None" else None)
    known = REFUSALS.get(code) if isinstance(code, int) else None
    return Refused(known or Failure.NOT_SAID)


def _dict(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, dict) else {}
