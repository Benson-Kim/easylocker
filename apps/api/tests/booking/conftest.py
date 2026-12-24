from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.callers import settings_for
from devdb.identity import Person, Service, done
from devdb.places import EVERY_DAY, SIZE, new_location, rule, terms_of
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.consumers import CONSUMERS
from app.features.locations.commands import LocationStep
from app.features.locations.fakes import NothingMissing
from app.features.locations.wiring import location_commands
from app.main import create_app
from app.shared.consumers import Lane
from app.shared.rate_limits import LocalRateLimiter
from app.shared.request_context import Actor, RequestContext
from worker.delivery import LaneWorker

CBD = "Nairobi CBD"
PHONE = "0712345678"


@dataclass
class Market:
    """The whole application behind real sign-in, with an operator who runs places and prices."""

    service: Service
    admin: Person
    operations: Person

    def place(self, *, max_parcels: int = 10, commission: str = "20.00", **changes: Any) -> str:
        """An active location. Its contract and compliance records count as present, because
        nothing stores them yet."""
        staff = self.operations
        location = done(staff.send("POST", "/locations", new_location(**changes)))["id"]
        hours = {"version": 1, "weekly": EVERY_DAY, "exceptions": []}
        done(staff.send("PUT", f"/locations/{location}/opening-hours", hours))
        terms = terms_of(max_parcels=max_parcels, commission=commission)
        done(staff.send("PUT", f"/locations/{location}/terms", terms))
        context = RequestContext(Actor.system(), uuid4().hex, self.service.clock)
        with self.service.kernel.transactions.begin(context) as uow:
            step = LocationStep(UUID(location), 2)
            location_commands(uow, NothingMissing()).activate(step)
        return str(location)

    def hub(self, area: str) -> str:
        return self.place(kind="hub", area=area, name=f"{area} hub")

    def publish(self, *rules: Any, kind: str = "party") -> Any:
        staff = self.operations
        body = {"kind": kind, "name": "Prices", "currency": "KES", "rules": list(rules)}
        card = done(staff.send("POST", "/rate-cards", body))
        return done(staff.send("POST", f"/rate-cards/{card['id']}/publish", {"version": 1}))

    def seller(self, name: str = "Mama Mboga") -> Person:
        """Approved, and signed in."""
        owner = self.service.seller(self.admin, name)
        done(self.decide(owner, "approve", 1))
        self.collect_from(owner)
        return owner

    def address(self, seller: Person, area: str | None) -> str:
        body = {"text": "Third floor", "area": area}
        address: str = done(seller.send("POST", "/addresses", body))["id"]
        return address

    def collect_from(self, seller: Person, area: str = CBD, version: int = 0) -> Any:
        body = {"version": version, "address_id": self.address(seller, area)}
        return done(seller.send("PUT", "/collection-address", body))

    def set(self, name: str, value: Any, version: int = 0, **scope: Any) -> Any:
        body = {"version": version, "value": value, **scope}
        return done(self.operations.send("PUT", f"/settings/{name}", body))

    def with_real_limits(self) -> Any:
        """Counts bookings from now on, and answers with the status code."""
        self.service.app.state.rate_limiter = LocalRateLimiter(self.service.clock)
        return lambda seller, body: seller.send("POST", "/parcels", body).status_code

    def hand_over(self, seller: Person, count: int) -> None:
        """Books that many parcels and lets the seller give them away. Nothing on this branch
        records a hand-over through HTTP."""
        location = self.place(max_parcels=count)
        for _ in range(count):
            done(seller.send("POST", "/parcels", self.to_point(seller, location)))
        with self.service.kernel.transactions.sessions.begin() as session:
            session.execute(
                text(
                    "UPDATE parcel SET status = 'IN_TRANSIT', holder_kind = 'LOCATION',"
                    " holder_id = destination_location_id"
                    " WHERE seller_organisation_id = :seller AND status = 'BOOKED'"
                ),
                {"seller": seller.organisation_id},
            )

    def decide(self, seller: Person, step: str, version: int) -> Any:
        body = {"version": version, "reason": "Checked by phone"}
        return self.operations.send("POST", f"/sellers/{seller.organisation_id}/{step}", body)

    def quote(self, seller: Person, **query: Any) -> Any:
        return done(
            self.service.client.request(
                "GET",
                "/quotes",
                params={"from_area": CBD, **SIZE, **query},
                headers={"Authorization": f"Bearer {seller.token}"},
            )
        )

    def booking(self, quote: Any, destination: dict[str, Any], **changes: Any) -> dict[str, Any]:
        return {
            "quote_id": quote["quote_id"],
            "option_id": quote["options"][0]["id"],
            "destination": destination,
            "recipient": {
                "name": "Achieng Otieno",
                "phone": {"number": PHONE, "confirmation": PHONE},
            },
            "size": SIZE,
            "contents": "Leather shoes",
            "declared_value": "3000.00",
            "refused_goods": {"list_version": 1, "contains": []},
            "accepts_prohibited_items_rule": True,
            "pay_on_delivery": "0",
            **changes,
        }

    def to_point(self, seller: Person, location: str, **changes: Any) -> dict[str, Any]:
        quote = self.quote(seller, location_id=location)
        return self.booking(quote, {"kind": "POINT", "location_id": location}, **changes)

    def reserved(self, location: str) -> int:
        found = done(self.operations.get(f"/locations/{location}/occupancy"))
        reserved: int = found["reserved"]
        return reserved

    def deliver_events(self, lane: Lane = Lane.DEFAULT) -> None:
        transactions = self.service.kernel.transactions
        worker = LaneWorker(transactions, CONSUMERS, self.service.clock, lane=lane)
        while worker.deliver_next():
            pass


@pytest.fixture
def market(database, clock):
    app = create_app(settings_for(database), clock)
    with TestClient(app) as client:
        service = Service(app, client, clock)
        service.create_first_admin()
        service.lift_limits()
        admin = service.administrator()
        market = Market(service, admin, service.join(admin, "operations"))
        market.publish(rule("platform_fee", "10.00"), kind="platform")
        market.publish(
            rule("collect", "100.00"), rule("line_haul", "70.00"), rule("door", "150.00")
        )
        yield market
