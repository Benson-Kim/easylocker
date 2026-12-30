"""Infobip, https://www.infobip.com/docs/api/channels/sms. It uses our name for each message, so
its log answers for a message whose own answer was lost."""

import hashlib
import hmac
import json
from collections.abc import Mapping, Sequence
from datetime import timedelta
from types import MappingProxyType
from typing import Any

import httpx2

from app.features.messages.adapters.calls import Replied, call, refusal_of
from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import Accepted, Answer, NoAnswer, Refused, Report
from app.features.messages.ports import Sms, UnreadableReport
from app.shared.secret import Secret

NAME = "infobip"
MAX_REFERENCE = 200
MOST_REPORTS = 1000

PENDING, UNDELIVERABLE, DELIVERED, EXPIRED, REJECTED = 1, 2, 3, 4, 5
TO_THE_HANDSET = 5
NOBODY_KNOWS = 29
BY_STATUS: Mapping[int, Failure] = MappingProxyType(
    {
        6: Failure.NO_ROUTE,
        8: Failure.NO_ROUTE,
        10: Failure.BLOCKED,
        11: Failure.PROVIDER_FAULT,
        12: Failure.NO_CREDIT,
        13: Failure.BLOCKED,
        14: Failure.NOT_ALLOWED,
        15: Failure.PHONE_OFF,
        21: Failure.PROVIDER_FAULT,
        51: Failure.WRONG_NUMBER,
        52: Failure.WRONG_NUMBER,
    }
)


class Infobip:
    name = NAME
    names_attempts_itself = False
    can_be_asked = True

    def __init__(
        self,
        client: httpx2.Client,
        *,
        base_url: str,
        api_key: Secret,
        sender: str,
        report_url: Secret | None = None,
        signing_secret: Secret | None = None,
    ) -> None:
        self._client = client
        self._base = base_url.rstrip("/")
        self._sender = sender
        self._report_url = report_url
        self._signing_secret = signing_secret
        self._api_key = api_key

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"App {self._api_key.reveal()}", "Accept": "application/json"}

    def serves(self, phone: Secret) -> bool:
        return True

    def send(self, sms: Sms, timeout: timedelta) -> Answer:
        to = {"to": sms.to.reveal().removeprefix("+"), "messageId": str(sms.reference)}
        message: dict[str, Any] = {
            "sender": self._sender,
            "destinations": [to],
            "content": {"text": sms.text.reveal()},
        }
        if self._report_url is not None:
            delivery = {"url": self._report_url.reveal()}
            message["webhooks"] = {"delivery": delivery, "contentType": "application/json"}
        url = f"{self._base}/sms/3/messages"
        content = {"messages": [message]}
        reply = call(
            self._client, "POST", url, headers=self._headers, timeout=timeout, content=content
        )
        return _answer(reply) if isinstance(reply, Replied) else reply

    def ask(self, reference: str, timeout: timedelta) -> Report | None:
        """From the log, which keeps two days. A report can be fetched only once, a log entry as
        often as we ask."""
        url, wanted = f"{self._base}/sms/3/logs", {"messageId": reference}
        reply = call(
            self._client, "GET", url, headers=self._headers, timeout=timeout, params=wanted
        )
        if not isinstance(reply, Replied) or reply.status_code != 200:
            return None
        found = [report for report in _reports(reply.body) if report.reference == reference]
        return found[0] if found else None

    def read(self, body: bytes, signature: str | None) -> Sequence[Report]:
        if self._signing_secret is not None and not self._is_signed(body, signature):
            raise UnreadableReport
        try:
            sent = json.loads(body)
        except (ValueError, RecursionError):
            raise UnreadableReport from None
        if not isinstance(_dict(sent).get("results"), list):
            raise UnreadableReport
        return _reports(sent)

    def _is_signed(self, body: bytes, signature: str | None) -> bool:
        secret = self._signing_secret
        if secret is None or signature is None:
            return False
        right = hmac.digest(secret.reveal().encode(), body, hashlib.sha256).hex()
        given = signature.strip().removeprefix("sha256=").lower()
        return hmac.compare_digest(right.encode(), given.encode())


def _answer(reply: Replied) -> Answer:
    refused = refusal_of(reply.status_code)
    if refused is not None:
        return refused
    messages = _dict(reply.body).get("messages")
    if not isinstance(messages, list) or not messages:
        return NoAnswer()
    entry = _dict(messages[0])
    status = _dict(entry.get("status"))
    if status.get("groupId") in {PENDING, DELIVERED}:
        parts = _dict(entry.get("details")).get("messageCount")
        return Accepted(None, parts if isinstance(parts, int) and 0 < parts < 100 else None)
    return Refused(_because(status))


def _reports(body: Any) -> list[Report]:
    results = _dict(body).get("results")
    found = []
    for item in results[:MOST_REPORTS] if isinstance(results, list) else []:
        entry = _dict(item)
        reference, status = entry.get("messageId"), _dict(entry.get("status"))
        if not isinstance(reference, str) or not 0 < len(reference) <= MAX_REFERENCE:
            continue
        group = status.get("groupId")
        if group == DELIVERED and status.get("id") == TO_THE_HANDSET:
            found.append(Report(reference))
        elif group in {UNDELIVERABLE, EXPIRED, REJECTED} and status.get("id") != NOBODY_KNOWS:
            found.append(Report(reference, _because(status)))
    return found


def _because(status: Mapping[str, Any]) -> Failure:
    number = status.get("id")
    known = BY_STATUS.get(number) if isinstance(number, int) else None
    return known or Failure.NOT_SAID


def _dict(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, dict) else {}
