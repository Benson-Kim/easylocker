import hashlib
import hmac
import io
import json
import logging
from datetime import timedelta
from urllib.parse import parse_qs, urlencode
from uuid import uuid4

import httpx2
import pytest
from devdb.callers import TEST_KEYS

from app.consumers import CONSUMERS, providers
from app.features.messages.adapters.africas_talking import LIVE, SANDBOX, AfricasTalking
from app.features.messages.adapters.calls import LARGEST_ANSWER, new_client
from app.features.messages.adapters.chosen import (
    NothingCanBeSentError,
    providers_from,
    report_url,
)
from app.features.messages.adapters.console import Console
from app.features.messages.adapters.infobip import Infobip
from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import Accepted, NoAnswer, Refused, Report
from app.features.messages.ports import Sms, UnreadableReport
from app.features.messages.wiring import desk_from
from app.shared.consumers import Lane
from app.shared.secret import Secret
from app.shared.settings import MessageSettings

PHONE = "+254712345678"
KEY, SIGNING = "k" * 24, "s" * 24
SMS = Sms(Secret(PHONE), Secret("Njeri: code 482916 & 1+1"), uuid4())
SOON = timedelta(seconds=5)


def answering(reply) -> tuple[httpx2.Client, list[httpx2.Request]]:
    seen: list[httpx2.Request] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        request.read()
        seen.append(request)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return new_client(httpx2.MockTransport(handle)), seen


def first(reply, username: str = "duka"):
    client, seen = answering(reply)
    return AfricasTalking(client, username=username, api_key=Secret(KEY), sender="DUKA"), seen


def second(reply, **more):
    client, seen = answering(reply)
    base = "https://x1.api.infobip.example"
    return Infobip(client, base_url=base, api_key=Secret(KEY), sender="DUKA2", **more), seen


def entry(code: int, message_id: str = "ATXid_1") -> httpx2.Response:
    recipient = {"statusCode": code, "number": PHONE, "messageId": message_id, "cost": "x"}
    return httpx2.Response(201, json={"SMSMessageData": {"Recipients": [recipient]}})


def test_the_first_provider_is_sent_a_form_with_the_key_in_a_header() -> None:
    provider, seen = first(entry(101))
    assert provider.send(SMS, SOON) == Accepted("ATXid_1")
    [request] = seen
    assert (request.method, str(request.url)) == ("POST", LIVE)
    assert request.headers["apiKey"] == KEY
    assert parse_qs(request.content.decode()) == {
        "username": ["duka"],
        "to": [PHONE],
        "message": [SMS.text.reveal()],
        "bulkSMSMode": ["1"],
        "from": ["DUKA"],
    }
    assert KEY not in request.content.decode()


def test_the_sandbox_has_an_address_of_its_own() -> None:
    provider, seen = first(entry(101), "sandbox")
    provider.send(SMS, SOON)
    assert str(seen[0].url) == SANDBOX


@pytest.mark.parametrize(
    ("reply", "answer"),
    [
        (entry(100), Accepted("ATXid_1")),
        (entry(102), Accepted("ATXid_1")),
        (entry(101, "None"), Accepted(None)),
        (entry(403), Refused(Failure.WRONG_NUMBER)),
        (entry(405), Refused(Failure.NO_CREDIT)),
        (entry(406), Refused(Failure.BLOCKED)),
        (entry(500), Refused(Failure.PROVIDER_FAULT)),
        (entry(999), Refused(Failure.NOT_SAID)),
        (
            httpx2.Response(401, text="The supplied authentication is invalid"),
            Refused(Failure.NOT_ALLOWED),
        ),
        (httpx2.Response(503, text="down"), NoAnswer(Failure.PROVIDER_FAULT)),
        (
            httpx2.Response(302, headers={"location": "https://evil.example"}),
            Refused(Failure.PROVIDER_FAULT),
        ),
        (
            httpx2.Response(201, json={"SMSMessageData": {"Recipients": []}}),
            Refused(Failure.NOT_ALLOWED),
        ),
        (httpx2.Response(201, json={"SMSMessageData": None}), NoAnswer()),
        (httpx2.Response(201, json=[1]), NoAnswer()),
        (httpx2.Response(200, text="<html>"), NoAnswer()),
        (httpx2.Response(200, content=b"x" * (LARGEST_ANSWER + 1)), NoAnswer()),
        (httpx2.ConnectError("no"), Refused(Failure.UNREACHABLE)),
        (httpx2.ConnectTimeout("no"), Refused(Failure.UNREACHABLE)),
        (httpx2.ReadTimeout("no"), NoAnswer()),
        (httpx2.RemoteProtocolError("no"), NoAnswer()),
    ],
)
def test_every_answer_of_the_first_provider_means_something(reply, answer) -> None:
    provider, _ = first(reply)
    assert provider.send(SMS, SOON) == answer


def report_form(**fields: str) -> bytes:
    return urlencode(
        {"id": "ATXid_1", "phoneNumber": PHONE, "networkCode": "63902", **fields}
    ).encode()


@pytest.mark.parametrize(
    ("fields", "reports"),
    [
        ({"status": "Success"}, [Report("ATXid_1")]),
        ({"status": "Submitted"}, []),
        ({"status": "Buffered"}, []),
        (
            {"status": "Failed", "failureReason": "UserDoesNotExist"},
            [Report("ATXid_1", Failure.WRONG_NUMBER)],
        ),
        ({"status": "Failed"}, [Report("ATXid_1", Failure.NOT_SAID)]),
        (
            {"status": "Failed", "failureReason": "SomethingNew"},
            [Report("ATXid_1", Failure.NOT_SAID)],
        ),
        ({"status": "AbsentSubscriber"}, [Report("ATXid_1", Failure.PHONE_OFF)]),
        (
            {"status": "Rejected", "failureReason": "UserInBlackList"},
            [Report("ATXid_1", Failure.BLOCKED)],
        ),
    ],
)
def test_reports_of_the_first_provider(fields, reports) -> None:
    provider, _ = first(entry(101))
    assert provider.read(report_form(**fields), None) == reports


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"\xff\xfe",
        b"status=Success",
        b"id=&status=Success",
        b"id=1&status=Exploded",
        b"id=" + b"9" * 201 + b"&status=Success",
        b"&".join(b"a%d=1" % number for number in range(50)),
        b'{"id": "1"}',
    ],
)
def test_what_is_no_report_is_refused(body) -> None:
    provider, _ = first(entry(101))
    with pytest.raises(UnreadableReport):
        provider.read(body, None)


def status(group: int, number: int) -> dict:
    return {"groupId": group, "id": number, "name": "X"}


def taken(group: int = 1, number: int = 26) -> httpx2.Response:
    message = {"messageId": str(SMS.reference), "status": status(group, number)}
    message["details"] = {"messageCount": 1}
    return httpx2.Response(200, json={"bulkId": "b", "messages": [message]})


def test_the_second_provider_uses_our_name_for_the_message() -> None:
    hook = Secret("https://api.example/message-reports/infobip/hidden")
    provider, seen = second(taken(), report_url=hook)
    assert provider.send(SMS, SOON) == Accepted(None, 1)
    [request] = seen
    assert str(request.url) == "https://x1.api.infobip.example/sms/3/messages"
    assert request.headers["authorization"] == f"App {KEY}"
    [message] = json.loads(request.content)["messages"]
    assert message["destinations"] == [{"to": PHONE[1:], "messageId": str(SMS.reference)}]
    assert (message["sender"], message["content"]) == ("DUKA2", {"text": SMS.text.reveal()})
    assert message["webhooks"]["delivery"]["url"] == hook.reveal()


@pytest.mark.parametrize(
    ("reply", "answer"),
    [
        (taken(5, 12), Refused(Failure.NO_CREDIT)),
        (taken(5, 6), Refused(Failure.NO_ROUTE)),
        (taken(5, 777), Refused(Failure.NOT_SAID)),
        (httpx2.Response(200, json={"messages": []}), NoAnswer()),
        (httpx2.Response(500), NoAnswer(Failure.PROVIDER_FAULT)),
        (httpx2.ReadTimeout("no"), NoAnswer()),
    ],
)
def test_every_answer_of_the_second_provider_means_something(reply, answer) -> None:
    provider, _ = second(reply)
    assert provider.send(SMS, SOON) == answer


def results(*items: tuple[str, int, int]) -> bytes:
    entries = [
        {"messageId": name, "status": status(group, number)} for name, group, number in items
    ]
    return json.dumps({"results": entries}).encode()


def test_one_call_can_carry_many_reports_and_only_final_ones_count() -> None:
    provider, _ = second(taken())
    body = results(("a", 3, 5), ("b", 1, 7), ("c", 3, 2), ("d", 4, 15), ("e", 2, 4), ("f", 4, 29))
    assert provider.read(body, None) == [
        Report("a"),
        Report("d", Failure.PHONE_OFF),
        Report("e", Failure.NOT_SAID),
    ]


def test_with_a_signing_secret_only_signed_reports_are_read() -> None:
    provider, _ = second(taken(), signing_secret=Secret(SIGNING))
    body = results(("a", 3, 5))
    right = hmac.new(SIGNING.encode(), body, hashlib.sha256).hexdigest()
    assert provider.read(body, right) == provider.read(body, f"sha256={right.upper()}")
    for wrong in (None, "", right[:-1], right[::-1], "é"):
        with pytest.raises(UnreadableReport):
            provider.read(body, wrong)
    with pytest.raises(UnreadableReport):
        provider.read(body + b" ", right)


@pytest.mark.parametrize("body", [b"", b"[]", b"{}", b'{"results": 1}', b"[" * 5000, b"id=1"])
def test_the_second_provider_refuses_what_is_no_report(body) -> None:
    provider, _ = second(taken())
    with pytest.raises(UnreadableReport):
        provider.read(body, None)


def test_a_lost_answer_is_looked_up_in_the_log() -> None:
    mine, other = str(SMS.reference), str(uuid4())
    reply = httpx2.Response(200, content=results((other, 3, 5), (mine, 3, 5)))
    provider, seen = second(reply)
    assert provider.ask(mine, SOON) == Report(mine)
    assert seen[0].url.params["messageId"] == mine
    for silent in (httpx2.Response(500), httpx2.ReadTimeout("no"), httpx2.Response(200, text="x")):
        assert second(silent)[0].ask(mine, SOON) is None


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_the_console_shows_a_message_only_to_a_person(caplog) -> None:
    caplog.set_level(logging.DEBUG)
    seen, piped = Terminal(), io.StringIO()
    for output in (seen, piped):
        assert isinstance(Console(output).send(SMS, SOON), Accepted)
    assert "482916" in seen.getvalue()
    assert piped.getvalue() == ""
    assert "482916" not in caplog.text
    assert "712345678" not in caplog.text


def settings(environment: str = "production", **values) -> MessageSettings:
    base = {"database_url": "postgresql+psycopg://a:b@localhost/x", "environment": environment}
    return MessageSettings(_env_file=None, **base, **values)


ONE = {
    "sms_report_secret": "r" * 40,
    "africastalking_username": "duka",
    "africastalking_api_key": KEY,
    "africastalking_sender": "DUKA",
}
TWO = {
    "infobip_base_url": "https://x1.api.infobip.example",
    "infobip_api_key": KEY,
    "infobip_sender": "DUKA2",
}


@pytest.fixture(autouse=True)
def _no_environment(monkeypatch) -> None:
    for name in {**ONE, **TWO, "sms_providers": ""}:
        monkeypatch.delenv(name.upper(), raising=False)


def names(found) -> list[str]:
    return [provider.name for provider in found]


@pytest.mark.parametrize("environment", ["ci", "staging", "production"])
def test_without_a_provider_the_server_says_that_nothing_can_be_sent(environment) -> None:
    with pytest.raises(NothingCanBeSentError, match="SMS_PROVIDERS"):
        providers_from(settings(environment))
    with pytest.raises(NothingCanBeSentError, match="console"):
        providers_from(settings(environment, sms_providers="africastalking,console", **ONE))


def test_the_worker_does_not_start_when_it_could_send_nothing(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://a:b@localhost/x")
    monkeypatch.setenv("ENVIRONMENT", "production")
    for name, value in TEST_KEYS.items():
        monkeypatch.setenv(name.upper(), value)
    providers.cache_clear()
    for lane in (Lane.CODE, Lane.MESSAGE):
        with pytest.raises(NothingCanBeSentError, match="SMS_PROVIDERS"):
            CONSUMERS.prepare([lane])


def test_the_web_server_starts_and_says_so_loudly(caplog) -> None:
    """Phones, shops and trackers need it, also when no SMS leaves."""
    desk = desk_from(settings("production"))
    assert (list(desk.providers), desk.report_secret) == ([], None)
    [said] = [record for record in caplog.records if "nothing_can_be_sent" in record.message]
    assert said.levelname == "ERROR"


def test_development_writes_to_the_console() -> None:
    assert names(providers_from(settings("local"))) == ["console"]


def test_the_order_in_the_environment_is_the_order_of_preference() -> None:
    chosen = settings(sms_providers=" infobip , africastalking", **ONE, **TWO)
    assert names(providers_from(chosen)) == ["infobip", "africastalking"]


@pytest.mark.parametrize(
    "missing",
    ["africastalking_api_key", "africastalking_sender", "infobip_sender", "sms_report_secret"],
)
def test_what_is_missing_is_named_and_no_value_is_shown(missing) -> None:
    given = {name: value for name, value in {**ONE, **TWO}.items() if name != missing}
    with pytest.raises(NothingCanBeSentError) as refused:
        providers_from(settings(sms_providers="africastalking,infobip", **given))
    assert missing.upper() in str(refused.value)
    assert KEY not in str(refused.value)


def test_a_provider_named_twice_or_without_https_is_refused() -> None:
    with pytest.raises(NothingCanBeSentError, match="twice"):
        providers_from(settings(sms_providers="infobip,infobip", **ONE, **TWO))
    plain = {**TWO, "infobip_base_url": "http://x1.api.infobip.example"}
    with pytest.raises(NothingCanBeSentError, match="https"):
        providers_from(settings(sms_providers="infobip", **ONE, **plain))


@pytest.mark.parametrize("name", ["DU", "MORE THAN 11", "ABCDEFGHIJKL", "DUKA!"])
def test_a_sender_name_the_networks_would_refuse_is_refused_here(name) -> None:
    with pytest.raises(ValueError, match="africastalking_sender"):
        settings(**{**ONE, "africastalking_sender": name})


def test_the_address_for_reports_is_a_secret() -> None:
    chosen = settings(public_api_url="https://api.example/", **ONE)
    url = report_url(chosen, "infobip")
    assert url.reveal() == f"https://api.example/message-reports/infobip/{'r' * 40}"
    assert "r" * 40 not in repr([url, chosen])
    assert report_url(settings(**ONE), "infobip") is None
