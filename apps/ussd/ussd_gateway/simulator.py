"""A basic phone and the network between it and us, for tests and for trying the menu by hand:

    python -m ussd_gateway.simulator http://127.0.0.1:8010/ussd/africastalking/SECRET 0712345678

It does what the help pages of Africa's Talking describe and what networks are known to do: repeat
a step, lose an answer and drop a call. What it does not know is in the runbook.
"""

import sys
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from itertools import count
from uuid import uuid4

Post = Callable[[Mapping[str, str]], str]
SERVICE_CODE = "*384*1234#"


class CallIsOverError(Exception):
    pass


@dataclass
class Call:
    post: Post
    phone: str
    typed: list[str] = field(default_factory=list)
    reference: str = field(default_factory=lambda: f"ATUid_{uuid4().hex}")
    screen: str = ""
    goes_on: bool = True

    def fields(self) -> dict[str, str]:
        return {
            "sessionId": self.reference,
            "serviceCode": SERVICE_CODE,
            "phoneNumber": self.phone,
            "networkCode": "63902",
            "text": "*".join(self.typed),
        }

    def send(self) -> str:
        """The step as it stands, which is a repeat when nothing was typed since."""
        kind, _, self.screen = self.post(self.fields()).partition(" ")
        if kind not in {"CON", "END"}:
            raise ValueError("the network would show an error of its own")
        self.goes_on = kind == "CON"
        return self.screen

    def type(self, digits: str) -> str:
        if not self.goes_on:
            raise CallIsOverError
        self.typed.append(digits)
        return self.send()

    def type_without_answer(self, digits: str) -> None:
        """The step reaches us, and the answer is lost on the way back."""
        before = self.screen, self.goes_on
        self.type(digits)
        self.screen, self.goes_on = before


@dataclass
class BasicPhone:
    post: Post
    number: str
    calls: count = field(default_factory=lambda: count(1))  # type: ignore[type-arg]

    def dial(self, behind_the_code: str = "") -> Call:
        call = Call(self.post, self.number, behind_the_code.split("*") if behind_the_code else [])
        call.send()
        return call


def _post_to(url: str) -> Post:
    def post(fields: Mapping[str, str]) -> str:
        body = urllib.parse.urlencode(fields).encode()
        with urllib.request.urlopen(url, body, timeout=15) as answer:  # noqa: S310
            text: str = answer.read().decode()
            return text

    return post


def main(url: str, phone: str) -> None:
    number = "+254" + phone.removeprefix("+254").removeprefix("0")
    call = BasicPhone(_post_to(url), number).dial()
    while True:
        sys.stdout.write(f"\n{call.screen}\n")
        if not call.goes_on:
            return
        sys.stdout.write("> ")
        sys.stdout.flush()
        call.type(sys.stdin.readline().strip())


if __name__ == "__main__":
    main(*sys.argv[1:])
