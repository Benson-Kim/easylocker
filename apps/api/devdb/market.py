"""The whole application behind real sign-in, with places, prices, a seller and phones on a road
between them. For tests and for the stage that the field app is played on."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.consumers import CONSUMERS
from app.features.locations.commands import LocationStep
from app.features.locations.fakes import NothingMissing
from app.features.locations.wiring import location_commands
from app.features.parcels.wiring import parcel_jobs
from app.features.pay_on_delivery.wiring import CHASE_ANSWERS
from app.features.settings.domain.registry import known
from app.main import create_app
from app.partners import PARCEL_PARTNERS
from app.shared.consumers import Lane
from app.shared.rate_limits import LocalRateLimiter
from app.shared.request_context import Actor, RequestContext
from devdb.callers import settings_for
from devdb.clock import FrozenClock
from devdb.fixtures import Database
from devdb.identity import Person, Service, done
from devdb.papers import papers_on_file
from devdb.places import EVERY_DAY, SIZE, new_location, rule, terms_of
from devdb.road import Road
from device_sim.payloads import HolderRef
from worker.delivery import LaneWorker

CBD, WESTLANDS = "Nairobi CBD", "Westlands"
PHONE = "0712345678"


def _expect(found: object, wanted: object) -> None:
    if found != wanted:
        raise AssertionError(f"{found} instead of {wanted}")


@dataclass
class Market:
    """The whole application behind real sign-in, with an operator who runs places and prices."""

    service: Service
    admin: Person
    operations: Person
    colleague: Person | None = None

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
        if not known(name).needs_two:
            return done(self.operations.send("PUT", f"/settings/{name}", body))
        first, second = self.two_of_operations()
        request = {**body, "name": name, "reason": "For a test"}
        asked = done(first.send("POST", "/setting-requests", request))
        path = f"/setting-requests/{asked['id']}/approve"
        return done(second.send("POST", path, {"version": 1}))

    def two_of_operations(self) -> tuple[Person, Person]:
        """Both signed in just now."""
        if self.colleague is None:
            admin = self.signed_in_just_now(self.admin)
            self.colleague = self.service.join(admin, "operations")
        self.colleague = self.signed_in_just_now(self.colleague)
        return self.signed_in_just_now(self.operations), self.colleague

    def signed_in_just_now(self, person: Person) -> Person:
        now = self.service.clock.now()
        if person.signed_in_at and now - person.signed_in_at < timedelta(minutes=1):
            return person
        return self.service.sign_in_again(person)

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


@dataclass
class Trip:
    """A route from the seller over a hub to a point in another area, and phones along it. The
    application has the partners of a running system, and there is no platform fee, because
    nothing collects one yet."""

    market: Market
    road: Road
    seller: Person
    hub: str
    last_hub: str
    point: str
    rider: Any
    hub_desk: Any
    shop: Any

    @property
    def clock(self) -> Any:
        return self.market.service.clock

    @property
    def seller_holder(self) -> HolderRef:
        return HolderRef(kind="SELLER", id=self.seller.organisation_id)

    def book(self, **changes: Any) -> str:
        body = self.market.to_point(self.seller, self.point, **changes)
        return self._booked(body)

    def book_to_door(self, **changes: Any) -> str:
        door = {"kind": "DOOR", "address_id": self.market.address(self.seller, WESTLANDS)}
        quote = self.market.quote(self.seller, to_area=WESTLANDS)
        return self._booked(self.market.booking(quote, door, **changes))

    def _booked(self, body: dict[str, Any]) -> str:
        parcel: str = done(self.seller.send("POST", "/parcels", body))["id"]
        self.road.work()
        return parcel

    def collected(self, parcel: str) -> str:
        """The rider fetched it from the seller, with the seller's code."""
        self.road.assign(parcel, self.rider)
        self.rider.fetch()
        _expect(self.rider.enter(parcel, self.road.code(parcel, "collect")).outcome, "ACCEPTED")
        _expect(self.rider.sync()[-1], ("APPLIED", None))
        return parcel

    def at_hub(self, parcel: str) -> str:
        self.collected(parcel)
        self.hub_desk.take(parcel, self.rider.holder)
        _expect(self.hub_desk.sync(), [("APPLIED", None)])
        self.road.work()
        return parcel

    def at_point(self, parcel: str) -> str:
        """Waiting for its recipient, and the shop's phone has what it needs."""
        self.at_hub(parcel)
        self.rider.take(parcel, self.hub_desk.holder)
        _expect(self.rider.sync(), [("APPLIED", None)])
        self.shop.take(parcel, self.rider.holder)
        _expect(self.shop.sync(), [("APPLIED", None)])
        self.road.work()
        self.shop.fetch()
        return parcel

    def close(self, location: str) -> None:
        staff = self.market.operations
        version = done(staff.get(f"/locations/{location}"))["version"]
        done(staff.send("POST", f"/locations/{location}/drain", {"version": version}))

    def sign_staff_in(self) -> None:
        """They are signed out after 12 hours."""
        market = self.market
        market.admin = market.service.sign_in_again(market.admin)
        market.operations = market.service.sign_in_again(market.operations)
        self.road.admin, self.road.operations = market.admin, market.operations

    def take_pay_on_delivery(self) -> None:
        till = {"version": 0, "till": "55501"}
        done(self.seller.send("PUT", "/pay-on-delivery/till", till))

    def ask_back(self, parcel: str, person: Person | None = None, **more: Any) -> Any:
        version = self.road.parcel(parcel)["version"]
        sender = person or self.seller
        return sender.send("POST", f"/parcels/{parcel}/return", {"version": version, **more})

    def answer(self, parcel: str, step: str, person: Person | None = None, **more: Any) -> Any:
        path = f"/pay-on-delivery/{parcel}"
        version = done(self.seller.get(path))["version"]
        sender = person or self.seller
        return sender.send("POST", f"{path}/{step}", {"version": version, **more})

    def paid_by_word(self, parcel: str, phone: Any) -> None:
        phone.device.record_unchecked("PAYMENT_CLAIMED", {"parcel_id": parcel})
        _expect(phone.sync()[-1], ("APPLIED", None))

    def back_from_hub(self, parcel: str) -> None:
        """The hub gives it to the seller, against the seller's code."""
        self.road.work()
        self.hub_desk.fetch()
        self.hub_desk.enter(parcel, self.road.code(parcel, "return"))
        _expect(self.hub_desk.sync(), [("APPLIED", None)])
        _expect(self.road.status(parcel), "RETURNED")

    def chase(self) -> int:
        return CHASE_ANSWERS.run(self.market.service.kernel.transactions, self.clock)

    def expire(self) -> int:
        job = parcel_jobs(PARCEL_PARTNERS)[0]
        return job.run(self.market.service.kernel.transactions, self.clock)

    def support(self) -> Person:
        return self.market.service.join(self.market.admin, "support")


@contextmanager
def opened_market(database: Database, clock: FrozenClock) -> Iterator[Market]:
    app = create_app(settings_for(database), clock)
    with papers_on_file(database), TestClient(app) as client:
        service = Service(app, client, clock)
        service.create_first_admin()
        service.lift_limits()
        admin = service.administrator()
        market = Market(service, admin, service.join(admin, "operations"))
        market.publish(rule("platform_fee", "10.00"), kind="platform")
        market.publish(
            rule("collect", "100.00"),
            rule("line_haul", "70.00"),
            rule("door", "150.00"),
            rule("return", "80.00"),
        )
        yield market


def opened_trip(market: Market) -> Trip:
    market.service.clock.advance(timedelta(seconds=1))
    market.publish(rule("platform_fee", "0.00"), kind="platform")
    hub, last_hub = market.hub(CBD), market.hub(WESTLANDS)
    point = market.place(area=WESTLANDS)
    seller = market.seller()
    market.set("sellers.staffed_first_parcels", 0)
    road = Road(market.service, market.admin, market.operations)
    return Trip(
        market, road, seller, hub, last_hub, point, road.rider(), road.desk(hub), road.desk(point)
    )
