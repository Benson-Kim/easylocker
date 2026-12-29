"""What the gateway sends, read once and with nothing guessed."""

from urllib.parse import urlencode

import pytest

from ussd_gateway.africas_talking import AfricasTalking
from ussd_gateway.app import fields_of
from ussd_gateway.gateway import UnreadableCall

CALL = {
    "sessionId": "ATUid_0123456789abcdef",
    "serviceCode": "*384*1234#",
    "phoneNumber": "+254712345678",
    "text": "1*2",
}


def read(body: bytes):
    return AfricasTalking().read(fields_of(body))


def test_a_step_names_its_call_its_phone_and_what_was_typed() -> None:
    dialled = read(urlencode(CALL).encode())
    assert dialled.reference == CALL["sessionId"]
    assert dialled.phone.reveal() == "+254712345678"
    assert dialled.text == "1*2"
    assert "712345678" not in repr(dialled)


@pytest.mark.parametrize("sent", ["+254712345678", " 254712345678", "254712345678"])
def test_a_plus_that_got_lost_changes_nobodys_number(sent) -> None:
    body = "&".join(f"{name}={value}" for name, value in {**CALL, "phoneNumber": sent}.items())
    assert read(body.replace("#", "%23").encode()).phone.reveal() == "+254712345678"


@pytest.mark.parametrize(
    "change",
    [
        {"phoneNumber": ""},
        {"phoneNumber": "unknown"},
        {"phoneNumber": "+254712"},
        {"phoneNumber": "0712345678"},
        {"phoneNumber": "+254712345678,+254712345679"},
        {"phoneNumber": "+254712345678\n"},
        {"sessionId": ""},
        {"sessionId": "short"},
        {"sessionId": "a' OR 1=1 --"},
        {"sessionId": "x" * 200},
        {"text": "1" * 501},
    ],
)
def test_a_call_that_does_not_say_who_or_which_is_not_guessed_at(change) -> None:
    fields = {**CALL, **change}
    if change == {"phoneNumber": "+254712345678\n"}:
        assert read(urlencode(fields).encode()).phone.reveal() == "+254712345678"
        return
    with pytest.raises(UnreadableCall):
        read(urlencode(fields).encode())


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"\xff\xfe",
        b"sessionId=%ff%ff%ff%ff%ff%ff%ff%ff&phoneNumber=%2B254712345678",
        urlencode(CALL).encode() + b"&phoneNumber=%2B254799000111",
        urlencode({**CALL, **{f"x{n}": "1" for n in range(30)}}).encode(),
        b'{"sessionId": "ATUid_0123456789", "phoneNumber": "+254712345678"}',
        b"x" * 5000,
    ],
)
def test_a_body_that_two_readers_could_read_differently_is_refused(body) -> None:
    with pytest.raises(UnreadableCall):
        read(body)


def test_the_answer_says_whether_the_call_goes_on() -> None:
    gateway = AfricasTalking()
    assert gateway.answer("Hello\n1 Yes", goes_on=True) == "CON Hello\n1 Yes"
    assert gateway.answer("Bye", goes_on=False) == "END Bye"
