"""Drives the identity feature through its routes and its worker, for tests."""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import timedelta
from itertools import count
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from app.features.identity.commands.first_admin import CreateFirstAdmin
from app.features.identity.consumers import CodeDelivery, sign_in_code_consumer
from app.features.identity.domain.limits import Limit
from app.features.identity.ports import SignInCode
from app.features.identity.wiring import Identity
from app.shared.consumers import Consumers, Lane
from app.shared.http.kernel import Kernel
from app.shared.request_context import Actor, RequestContext
from app.shared.secret import Secret
from app.shared.uow import Transactions
from devdb.clock import FrozenClock
from worker.delivery import LaneWorker

GOOD_PASSWORD = "correct horse battery"  # noqa: S105
ADMIN_EMAIL = "root@example.test"
ADMIN_PHONE = "+254712000001"


class NoLimits:
    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        return None


class Outbox:
    """Receives the codes a provider would have sent."""

    def __init__(self) -> None:
        self.sent: list[SignInCode] = []

    def send(self, message: SignInCode, *, message_id: UUID, timeout: timedelta) -> None:
        self.sent.append(message)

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

    @property
    def identity(self) -> Identity:
        identity: Identity = self.app.state.identity
        return identity

    @property
    def kernel(self) -> Kernel:
        kernel: Kernel = self.app.state.kernel
        return kernel

    def lift_limits(self) -> None:
        self.app.state.identity = replace(self.identity, limiter=NoLimits())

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
        consumers = Consumers([sign_in_code_consumer(lambda: tools)])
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

    def try_password(self, email: str, password: str, *, key: str | None = None) -> Response:
        body = {"email": email, "password": password}
        return self.send("POST", "/sign-in/password", body, key=key)

    def sign_in(self, phone: str) -> Person:
        return Person(self, phone, done(self.try_code(phone, self.code_for(phone)))["token"])

    def new_number(self) -> str:
        return f"+254712000{next(self._numbers)}"

    def create_first_admin(self) -> None:
        context = RequestContext(Actor.system(), uuid4().hex, self.clock)
        with self.kernel.transactions.begin(context) as uow:
            self.identity.first_admin(uow).create(
                CreateFirstAdmin(ADMIN_EMAIL, "Root Admin", ADMIN_PHONE, Secret(GOOD_PASSWORD))
            )

    def administrator(self) -> Person:
        token = done(self.try_password(ADMIN_EMAIL, GOOD_PASSWORD))["token"]
        admin = Person(self, ADMIN_PHONE, token)
        admin.organisation_id = admin.session()["active_organisation_id"]
        return admin

    def join(
        self, inviter: Person, role: str, *, phone: str | None = None, name: str = "New Person"
    ) -> Person:
        """Invites someone into the inviter's organisation, who signs in and accepts."""
        phone = phone or self.new_number()
        body = {"full_name": name, "phone": phone, "role": role}
        invited = done(inviter.send("POST", inviter.members, body))
        person = self.sign_in(phone)
        if invited["status"] == "invited":
            done(person.send("POST", f"/invitations/{invited['id']}/accept"))
        return person.act_for(inviter.organisation_id)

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
