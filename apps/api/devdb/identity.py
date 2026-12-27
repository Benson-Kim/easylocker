"""Drives the identity feature through its routes and its worker, for tests."""

from collections.abc import Callable
from copy import copy
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from itertools import count
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy.orm import Session

from app.features.identity.commands.first_admin import CreateFirstAdmin
from app.features.identity.consumers import CodeDelivery, notice_consumer, sign_in_code_consumer
from app.features.identity.domain.notices import Notice
from app.features.identity.domain.roles import Role
from app.features.identity.domain.staff import APPROVERS, STAFF_ROLES
from app.features.identity.ports import SignInCode
from app.features.identity.wiring import Identity
from app.shared.consumers import Consumers, Lane
from app.shared.http.kernel import Kernel
from app.shared.rate_limits import LocalRateLimiter
from app.shared.request_context import Actor, RequestContext
from app.shared.secret import Secret
from app.shared.uow import Transactions
from devdb.clock import FrozenClock
from devdb.limits import NoLimits
from worker.delivery import LaneWorker

GOOD_PASSWORD = "correct horse battery"  # noqa: S105
ADMIN_EMAIL = "root@example.test"
ADMIN_PHONE = "+254712000001"


class Outbox:
    """Receives the messages a provider would have sent."""

    def __init__(self) -> None:
        self.sent: list[SignInCode] = []
        self.notices: list[tuple[str, Notice]] = []

    def send(self, message: SignInCode, *, message_id: UUID, timeout: timedelta) -> None:
        self.sent.append(message)

    def send_notice(
        self, phone: Secret, notice: Notice, *, message_id: UUID, timeout: timedelta
    ) -> None:
        self.notices.append((phone.reveal(), notice))

    @property
    def code(self) -> str:
        return self.sent[-1].code.reveal()


@dataclass
class Person:
    """Someone signed in, with the token they were given."""

    service: "Service" = field(repr=False)
    phone: str
    token: str
    organisation_id: str = ""
    email: str | None = None
    signed_in_at: datetime | None = None

    def __post_init__(self) -> None:
        self.signed_in_at = self.signed_in_at or self.service.clock.now()

    def send(self, method: str, path: str, body: Any = None, *, key: str | None = None) -> Response:
        return self.service.send(method, path, body, token=self.token, key=key)

    def get(self, path: str) -> Response:
        return self.service.send("GET", path, token=self.token)

    def session(self) -> Any:
        return done(self.get("/session"))

    @property
    def organisation(self) -> str:
        return f"/organisations/{self.organisation_id}"

    @property
    def members(self) -> str:
        return f"{self.organisation}/members"

    def act_for(self, organisation_id: str) -> "Person":
        choice = {"organisation_id": organisation_id}
        done(self.send("PUT", "/session/organisation", choice))
        self.organisation_id = organisation_id
        return self


def moment(text: str) -> datetime:
    """A time from an API answer. Python 3.10 does not read the `Z` it ends in."""
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def done(response: Response) -> Any:
    assert response.is_success, response.text  # noqa: S101
    return response.json()


def refusal(response: Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


class Service:
    """The running application, its clock, and a worker that delivers codes on request."""

    def __init__(self, app: FastAPI, client: TestClient, clock: FrozenClock) -> None:
        self.app = app
        self.client = client
        self.clock = clock
        self.phone = Outbox()
        self._numbers = count(100)
        self.founder: Person | None = None
        self.approver: Person | None = None

    @property
    def identity(self) -> Identity:
        identity: Identity = self.app.state.identity
        return identity

    @property
    def kernel(self) -> Kernel:
        kernel: Kernel = self.app.state.kernel
        return kernel

    def at(self, address: str) -> "Service":
        """The same application, called from another address."""
        elsewhere = copy(self)
        elsewhere.client = TestClient(self.app, client=(address, 50_000))
        return elsewhere

    def lift_limits(self) -> None:
        self.app.state.rate_limiter = NoLimits()
        self.app.state.identity = replace(self.identity, limiter=NoLimits())
        self.rest_for(lambda database, now: timedelta(days=1))

    def rest_for(self, rest: Callable[[Session, datetime], timedelta]) -> None:
        """How long staff stay signed in without doing anything."""
        self.app.state.identity = replace(self.identity, rest=rest)
        transactions = self.kernel.transactions
        authenticate = self.identity.authenticator(transactions, self.clock)
        self.app.state.kernel = replace(self.kernel, authenticate=authenticate)

    def count_everything(self) -> None:
        """Real limits at their full values, as when Redis answers."""
        limiter = LocalRateLimiter(self.clock)
        self.app.state.identity = replace(self.identity, limiter=limiter)

    def send(
        self,
        method: str,
        path: str,
        body: Any = None,
        *,
        token: str | None = None,
        key: str | None = None,
    ) -> Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        if method != "GET":
            headers["Idempotency-Key"] = key or uuid4().hex
        return self.client.request(method, path, json=body, headers=headers)

    def deliver_codes(self) -> int:
        tools = CodeDelivery(self.identity.codes, self.phone)
        consumers = Consumers(
            [sign_in_code_consumer(lambda: tools), notice_consumer(lambda: self.phone)]
        )
        transactions = Transactions(self.kernel.transactions.sessions, consumers)
        worker = LaneWorker(transactions, consumers, self.clock, lane=Lane.CODE)
        delivered = 0
        while worker.deliver_next():
            delivered += 1
        return delivered

    def request_code(self, phone: str) -> Response:
        return self.send("POST", "/sign-in/code-requests", {"phone": phone})

    def code_for(self, phone: str) -> str:
        done(self.request_code(phone))
        self.deliver_codes()
        return self.phone.code

    def try_code(self, phone: str, code: str, *, key: str | None = None) -> Response:
        return self.send("POST", "/sign-in/code", {"phone": phone, "code": code}, key=key)

    def try_password(
        self, email: str, password: str, *, code: str | None = None, key: str | None = None
    ) -> Response:
        body = {"email": email, "password": password}
        if code is not None:
            body["code"] = code
        return self.send("POST", "/sign-in/password", body, key=key)

    def sign_in(self, phone: str) -> Person:
        return Person(self, phone, done(self.try_code(phone, self.code_for(phone)))["token"])

    def staff_code(self, email: str, password: str = GOOD_PASSWORD) -> str:
        """The code that a right password brings to a staff member's phone."""
        assert refusal(self.try_password(email, password)) == (401, "code_needed")  # noqa: S101
        self.deliver_codes()
        return self.phone.code

    def sign_in_staff(self, email: str, phone: str, password: str = GOOD_PASSWORD) -> Person:
        answer = self.try_password(email, password, code=self.staff_code(email, password))
        return Person(self, phone, done(answer)["token"], email=email)

    def sign_in_again(self, person: Person) -> Person:
        fresh = (
            self.sign_in_staff(person.email, person.phone)
            if person.email
            else self.sign_in(person.phone)
        )
        return fresh.act_for(person.organisation_id)

    def set_password(self, phone: str) -> str:
        """Gives the person with this phone a password, and returns their email."""
        email = f"p{phone.removeprefix('+')}@example.test"
        body = {"email": email, "new_password": GOOD_PASSWORD}
        done(self.sign_in(phone).send("PUT", "/account/password-sign-in", body))
        return email

    def new_number(self) -> str:
        return f"+254712000{next(self._numbers)}"

    def create_first_admin(self) -> None:
        context = RequestContext(Actor.system(), uuid4().hex, self.clock)
        with self.kernel.transactions.begin(context) as uow:
            self.identity.first_admin(uow).create(
                CreateFirstAdmin(ADMIN_EMAIL, "Root Admin", ADMIN_PHONE, Secret(GOOD_PASSWORD))
            )

    def administrator(self) -> Person:
        admin = self.sign_in_staff(ADMIN_EMAIL, ADMIN_PHONE)
        admin.organisation_id = admin.session()["active_organisation_id"]
        self.founder = self.founder or admin
        return admin

    def member(self, admin: Person) -> Person:
        """Someone with an account, a password and no staff role."""
        phone = self.new_number()
        body = {"full_name": "Plain Member", "phone": phone, "role": "rider"}
        done(admin.send("POST", admin.members, body))
        email = self.set_password(phone)
        token = done(self.try_password(email, GOOD_PASSWORD))["token"]
        return Person(self, phone, token, email=email)

    def join(
        self, inviter: Person, role: str, *, phone: str | None = None, name: str = "New Person"
    ) -> Person:
        """Invites someone into the inviter's organisation, who signs in and accepts."""
        phone = phone or self.new_number()
        staff = Role(role) in STAFF_ROLES
        if staff:
            inviter = self.fresh(inviter)
            invited = self.give_staff(inviter, phone, role, name)
        else:
            body = {"full_name": name, "phone": phone, "role": role}
            invited = done(inviter.send("POST", inviter.members, body))
        email = self.set_password(phone) if staff else ""
        person = self.sign_in(phone)
        if invited["status"] == "invited":
            done(person.send("POST", f"/invitations/{invited['id']}/accept"))
        if staff:
            person = self.sign_in_staff(email, phone)
        joined = person.act_for(inviter.organisation_id)
        if self.approver is None and Role(role) in APPROVERS:
            self.approver = joined
        return joined

    def fresh(self, person: Person) -> Person:
        """The same person, signed in minutes ago."""
        since = self.clock.now() - (person.signed_in_at or self.clock.now())
        return person if since < timedelta(minutes=10) else self.sign_in_again(person)

    def give_staff(self, inviter: Person, phone: str, role: str, name: str = "New Person") -> Any:
        """A staff role as it is given: the first colleague by the administrator alone, and every
        other by two people. Answers with the member."""
        if self.approver is None and Role(role) not in APPROVERS:
            self.join(inviter, "operations", name="Second Person")
        if self.approver is None:
            body = {"full_name": name, "phone": phone, "role": role}
            return done(inviter.send("POST", inviter.members, body))
        body = {
            "organisation_id": inviter.organisation_id,
            "full_name": name,
            "phone": phone,
            "role": role,
            "reason": "We need more people",
        }
        asked = done(inviter.send("POST", "/staff-requests", body))
        return self.agree(inviter, asked)

    def agree(self, inviter: Person, asked: Any) -> Any:
        """The second person approves. Answers with the member."""
        second = self.approver
        if second is None or second.phone == inviter.phone:
            second = self.founder
        assert second is not None  # noqa: S101
        path = f"/staff-requests/{asked['id']}/approve"
        given = done(self.fresh(second).send("POST", path, {"version": asked["version"]}))
        members = done(inviter.get(f"{inviter.members}?limit=100"))["items"]
        return next(member for member in members if member["id"] == given["member_id"])

    def seller(self, admin: Person, name: str = "Mama Mboga") -> Person:
        """Someone who registered a business of their own and acts for it."""
        phone = self.new_number()
        body = {"full_name": f"{name} owner", "phone": phone, "role": "rider"}
        done(admin.send("POST", admin.members, body))
        owner = self.sign_in(phone)
        business = {"name": name, "legal_type": "business", "phone": phone}
        registered = done(owner.send("POST", "/organisations", business))
        return owner.act_for(registered["id"])


ServiceFactory = Callable[..., Service]
