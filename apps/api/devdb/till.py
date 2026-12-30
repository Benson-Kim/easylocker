"""Pays our fee in a test: the running application, its worker, and M-Pesa on bad days."""

from dataclasses import replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient
from httpx2 import Response

from app.features.payments.adapters.daraja import SANDBOX, Daraja, DarajaAccount
from app.features.payments.consumers import payment_consumers
from app.features.payments.ports import PayableClaim, RefundNotice
from app.features.payments.wiring import (
    PLACE_RECEIVED,
    WATCH_PAYMENTS,
    PaymentDesk,
    match_days,
    start_sweep,
)
from app.partners import CARRIAGE_TERMS
from app.partners.payments import AdministratorsOfSellers, confirm_fee, seller_names
from app.shared.consumers import Consumers, Lane
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from devdb.daraja import PretendDaraja
from devdb.identity import Person, Service, done
from worker.delivery import LaneWorker

REPORT_SECRET = "r" * 40
PAYBILL = "600100"
PAYER = "0712000999"


class Told:
    """What the seller would have read."""

    def __init__(self) -> None:
        self.refunds: list[RefundNotice] = []

    def refunded(self, notice: RefundNotice, *, message_id: UUID, timeout: timedelta) -> None:
        self.refunds.append(notice)


class Decided:
    """What claims decided and what they heard of us, without the claims."""

    def __init__(self) -> None:
        self.open: dict[UUID, PayableClaim] = {}
        self.heard: list[tuple[UUID, str, str]] = []

    def payable(self, claim_id: UUID) -> PayableClaim | None:
        claim = self.open.get(claim_id)
        if claim is None:
            return None
        done = {part for one, part, _ in self.heard if one == claim_id}
        left = {part: amount for part, amount in claim.left.items() if part not in done}
        return replace(claim, left=left) if left else None

    def paid(self, claim_id: UUID, part: str, reference: str, paid_at: datetime) -> None:
        self.heard.append((claim_id, part, reference))


class Till:
    def __init__(self, service: Service, *, can_refund: bool = True) -> None:
        self.service = service
        self.told = Told()
        self.claims = Decided()
        self.daraja = PretendDaraja(service.clock.now)
        account = DarajaAccount(
            SANDBOX,
            PAYBILL,
            Secret("a-key"),
            Secret("a-secret"),
            Secret("a-passkey"),
            Secret(f"https://api.example.test/payment-reports/{REPORT_SECRET}"),
            initiator="an-initiator" if can_refund else None,
            security_credential=Secret("a-credential") if can_refund else None,
            payout_shortcode="600200" if can_refund else None,
        )
        self.provider = Daraja(self.daraja.client(), account, service.clock)
        self.desk = PaymentDesk(
            self.provider,
            REPORT_SECRET,
            (),
            PAYBILL,
            CARRIAGE_TERMS,
            self._claims,
            AdministratorsOfSellers,
            seller_names,
        )
        service.app.state.payment_desk = self.desk
        self.consumers = Consumers(
            payment_consumers(lambda: self.provider, confirm_fee, self._claims, lambda: self.told)
        )

    def _claims(self, uow: UnitOfWork) -> "Decided":
        return self.claims

    def ask(self, seller: Person, *parcels: str, phone: str = PAYER, **changes: Any) -> Response:
        due = {item["id"]: item for item in done(seller.get("/fees/due?limit=100"))["items"]}
        total = sum(Decimal(due[one]["amount"]) for one in parcels if one in due)
        body = {"parcel_ids": parcels, "phone": phone, "expected_total": str(total or 1)}
        key = changes.pop("key", None)
        return seller.send("POST", "/fee-bills", {**body, **changes}, key=key)

    def bill(self, seller: Person, bill_id: str) -> Any:
        return done(seller.get(f"/fee-bills/{bill_id}"))

    def work(self) -> None:
        """What the worker does until nothing is due."""
        transactions, clock = self.service.kernel.transactions, self.service.clock
        lanes = [
            LaneWorker(transactions, self.consumers, clock, lane=lane)
            for lane in (Lane.PAYMENT, Lane.BULK, Lane.MESSAGE, Lane.DEFAULT)
        ]
        while any([lane.deliver_next() for lane in lanes]):
            pass

    def watch(self) -> int:
        return WATCH_PAYMENTS.run(self.service.kernel.transactions, self.service.clock)

    def sweep(self) -> None:
        """Reads M-Pesa's list, when it is time to, and finds out whose the money is."""
        transactions, clock = self.service.kernel.transactions, self.service.clock
        start_sweep(lambda: self.provider).run(transactions, clock)
        self.work()
        PLACE_RECEIVED.run(transactions, clock)
        self.work()

    def match(self) -> int:
        """Compares one day with M-Pesa's list, when one is due."""
        transactions, clock = self.service.kernel.transactions, self.service.clock
        return match_days(lambda: self.provider).run(transactions, clock)

    def pass_time(self, minutes: int, step: int = 1) -> None:
        """With the worker running all the while."""
        for _ in range(0, minutes, step):
            self.service.clock.advance(timedelta(minutes=step))
            self.watch()
            self.work()

    def report(
        self,
        body: bytes,
        kind: str = "prompt",
        secret: str = REPORT_SECRET,
        address: str = "196.201.214.200",
    ) -> Response:
        client = TestClient(self.service.app, client=(address, 50_000))
        path = f"/payment-reports/{secret}/{kind}"
        return client.post(path, content=body)
