"""The menu of a basic phone, over the same database and clock as the rest of a test."""

from collections.abc import Mapping
from typing import Any

from fastapi.testclient import TestClient

from app.shared.limits import RateLimiter
from app.shared.settings import UssdSettings
from devdb.identity import Service
from devdb.limits import NoLimits
from ussd_gateway.africas_talking import AfricasTalking
from ussd_gateway.app import Desk, create_app
from ussd_gateway.simulator import BasicPhone

SECRET = "s" * 40
PATH = f"/ussd/africastalking/{SECRET}"
SWITCHES = ("phone_menu.takes_refusals", "phone_menu.takes_payment_answers")


class PhoneMenu:
    def __init__(
        self,
        service: Service,
        limiter: RateLimiter | None = None,
        address: str = "10.0.0.7",
        **set_: Any,
    ) -> None:
        state = service.app.state
        settings: UssdSettings = UssdSettings.model_validate(
            {**state.kernel.settings.model_dump(), "ussd_secret": SECRET, **set_}
        )
        desk = Desk(
            settings,
            AfricasTalking(),
            service.kernel.transactions,
            service.clock,
            limiter or NoLimits(),
            messages=state.message_partners,
            buyers=state.buyer_partners,
        )
        self.app = create_app(desk)
        self.app.state.desk = desk
        self.client = TestClient(self.app, client=(address, 50_000), raise_server_exceptions=False)

    def post(self, fields: Mapping[str, str]) -> str:
        answer = self.client.post(PATH, data=dict(fields))
        assert answer.status_code == 200, answer.text  # noqa: S101
        return answer.text

    def phone(self, number: str) -> BasicPhone:
        return BasicPhone(self.post, number)
