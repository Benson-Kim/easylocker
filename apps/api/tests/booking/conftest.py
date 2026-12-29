from dataclasses import dataclass, field
from datetime import timedelta
from itertools import count
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.buyers import Browser
from devdb.callers import settings_for
from devdb.crew import Crew, Unit
from devdb.custody import DeviceWorld
from devdb.identity import Person, Service, done
from devdb.partners import custody_stand_ins
from devdb.places import EVERY_DAY, SIZE, new_location, rule, terms_of
from devdb.post import Post
from devdb.road import Road
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.consumers import CONSUMERS
from app.features.custody.fakes import FakeCustodyPartners
from app.features.locations.commands import LocationStep
from app.features.locations.fakes import NothingMissing
from app.features.locations.wiring import location_commands
from app.features.parcels.wiring import parcel_jobs
from app.features.pay_on_delivery.consumers import pay_on_delivery_consumers
from app.features.pay_on_delivery.domain.record import Channel
from app.features.pay_on_delivery.wiring import CHASE_ANSWERS
from app.features.settings.domain.registry import known
from app.main import create_app
from app.partners import PARCEL_PARTNERS
from app.partners.payments import AnswerersOfSellers
from app.shared.consumers import Consumers, Lane
from app.shared.rate_limits import LocalRateLimiter
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import Transactions
from device_sim.payloads import HolderRef
from easylocker_rules import Grant
from worker.delivery import LaneWorker

ADDRESSES = count(1)
CBD, WESTLANDS = "Nairobi CBD", "Westlands"
PHONE = "0712345678"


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
        service = self.service
        admin, first = service.sign_in_again(self.admin), service.sign_in_again(self.operations)
        if self.colleague is None:
            self.colleague = service.join(admin, "operations")
        self.colleague = service.sign_in_again(self.colleague)
        return first, self.colleague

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
            rule("collect", "100.00"),
            rule("line_haul", "70.00"),
            rule("door", "150.00"),
            rule("return", "80.00"),
        )
        yield market


@dataclass
class Counter:
    """A shop with a paired phone, and a seller whose buyers pay there. Everything is real but
    the codes: nothing in the running system gives the custody applier any yet. There is no
    platform fee, because nothing collects it yet either."""

    market: Market
    crew: Crew
    shop: Unit
    seller: Person
    told: list[Any] = field(default_factory=list)
    asked: list[Any] = field(default_factory=list)
    provider_is_down: bool = False

    @property
    def clock(self) -> Any:
        return self.market.service.clock

    def book(self, amount: str = "500", seller: Person | None = None) -> str:
        seller = seller or self.seller
        body = self.market.to_point(seller, self.shop.holder.id, pay_on_delivery=amount)
        parcel: str = done(seller.send("POST", "/parcels", body))["id"]
        return parcel

    def code(self, parcel: str, purpose: str) -> str:
        now = self.crew.now_ms()
        grant = Grant(str(uuid4()), parcel, None, purpose, now, now + 10**9, 10**9)
        self.crew.world.partners.grants.issue(grant)
        return grant.id

    def dropping_off(self, parcel: str, seller: Person | None = None) -> Any:
        """The shop takes the parcel in from its seller."""
        seller_id = (seller or self.seller).organisation_id
        giver, code = HolderRef(kind="SELLER", id=seller_id), self.code(parcel, "COLLECT")
        return self.crew.move(self.shop, parcel, giver, self.shop, kind="COLLECT", grant_id=code)

    def releasing(self, parcel: str) -> Any:
        """The shop hands the parcel over, with the recipient's right code."""
        taker, code = HolderRef(kind="RECIPIENT", id=parcel), self.code(parcel, "HANDOVER")
        return self.crew.move(self.shop, parcel, self.shop, taker, kind="HANDOVER", grant_id=code)

    def claiming(self, parcel: str, unit: Unit | None = None) -> Any:
        unit = unit or self.shop
        return unit.device.record_unchecked("PAYMENT_CLAIMED", {"parcel_id": parcel})

    def send(self, *events: Any, unit: Unit | None = None) -> list[tuple[str, str | None]]:
        unit = unit or self.shop
        return self.crew.outcomes(self.crew.send(unit, *events))

    def waiting(self, amount: str = "500") -> str:
        """A parcel at the shop, ready to be collected."""
        parcel = self.book(amount)
        assert self.send(self.dropping_off(parcel)) == [("APPLIED", None)]
        return parcel

    def payment(self, parcel: str, person: Person | None = None) -> Any:
        return done((person or self.seller).get(f"/pay-on-delivery/{parcel}"))

    def answer(
        self, parcel: str, step: str, person: Person | None = None, key: str | None = None, **body
    ) -> Any:
        version = {} if "version" in body else {"version": self.payment(parcel)["version"]}
        path = f"/pay-on-delivery/{parcel}/{step}"
        return (person or self.seller).send("POST", path, {**version, **body}, key=key)

    def chase(self) -> int:
        """One round of the worker's job."""
        return CHASE_ANSWERS.run(self.market.service.kernel.transactions, self.clock)

    def after(self, **time: Any) -> int:
        self.clock.advance(timedelta(**time))
        return self.chase()

    def messages(self) -> list[Any]:
        """Delivers what waits in the outbox, and returns what was said since the last time."""
        consumers = Consumers(pay_on_delivery_consumers(AnswerersOfSellers, lambda work: self))
        sessions = self.market.service.kernel.transactions.sessions
        worker = LaneWorker(
            Transactions(sessions, consumers), consumers, self.clock, lane=Lane.MESSAGE
        )
        while worker.deliver_next():
            pass
        said, self.told = self.told, []
        return said

    def _taken(self) -> Channel:
        if self.provider_is_down:
            raise TimeoutError
        return Channel.SMS

    def ask_seller(self, notice, *, message_id, timeout) -> Channel:
        """Kept apart from the rest: messages() is about what follows."""
        channel = self._taken()
        self.asked.append(notice)
        return channel

    def remind_seller(self, notice, *, message_id, timeout) -> Channel:
        channel = self._taken()
        self.told.append(notice)
        return channel

    def update_recipient(self, notice, *, message_id, timeout) -> None:
        self.told.append(notice)

    def tell_seller_to_settle(self, notice, *, message_id, timeout) -> None:
        self.told.append(("seller", notice))

    def tell_recipient_of_settlement(self, notice, *, message_id, timeout) -> None:
        self.told.append(("recipient", notice))

    def expire(self) -> int:
        """One round of the job that looks at the last day to collect."""
        job = parcel_jobs(PARCEL_PARTNERS)[0]
        return job.run(self.market.service.kernel.transactions, self.clock)

    def staff(self, role: str) -> Person:
        """Signed in just now: staff are signed out after 12 hours."""
        service = self.market.service
        return service.join(service.sign_in_again(self.market.admin), role)


@pytest.fixture
def counter(market, clock) -> Counter:
    fakes = FakeCustodyPartners()
    market.service.app.state.custody_partners = custody_stand_ins(fakes)
    clock.advance(timedelta(seconds=1))
    market.publish(rule("platform_fee", "0.00"), kind="platform")
    world = DeviceWorld(market.service.client, clock, fakes, has_operator=True)
    crew, place = Crew(world), market.place()
    world.known.add(UUID(place))
    seller = market.seller()
    done(seller.send("PUT", "/pay-on-delivery/till", {"version": 0, "till": "55501"}))
    shop = crew.desk(HolderRef(kind="LOCATION", id=place))
    return Counter(market, crew, shop, seller)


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
        assert self.rider.enter(parcel, self.road.code(parcel, "collect")).outcome == "ACCEPTED"
        assert self.rider.sync()[-1] == ("APPLIED", None)
        return parcel

    def at_hub(self, parcel: str) -> str:
        self.collected(parcel)
        self.hub_desk.take(parcel, self.rider.holder)
        assert self.hub_desk.sync() == [("APPLIED", None)]
        self.road.work()
        return parcel

    def at_point(self, parcel: str) -> str:
        """Waiting for its recipient, and the shop's phone has what it needs."""
        self.at_hub(parcel)
        self.rider.take(parcel, self.hub_desk.holder)
        assert self.rider.sync() == [("APPLIED", None)]
        self.shop.take(parcel, self.rider.holder)
        assert self.shop.sync() == [("APPLIED", None)]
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
        assert phone.sync()[-1] == ("APPLIED", None)

    def back_from_hub(self, parcel: str) -> None:
        """The hub gives it to the seller, against the seller's code."""
        self.road.work()
        self.hub_desk.fetch()
        self.hub_desk.enter(parcel, self.road.code(parcel, "return"))
        assert self.hub_desk.sync() == [("APPLIED", None)]
        assert self.road.status(parcel) == "RETURNED"

    def chase(self) -> int:
        return CHASE_ANSWERS.run(self.market.service.kernel.transactions, self.clock)

    def expire(self) -> int:
        job = parcel_jobs(PARCEL_PARTNERS)[0]
        return job.run(self.market.service.kernel.transactions, self.clock)

    def support(self) -> Person:
        return self.market.service.join(self.market.admin, "support")


@pytest.fixture
def trip(market, clock) -> Trip:
    clock.advance(timedelta(seconds=1))
    market.publish(rule("platform_fee", "0.00"), kind="platform")
    hub, last_hub = market.hub(CBD), market.hub(WESTLANDS)
    point = market.place(area=WESTLANDS)
    seller = market.seller()
    market.set("sellers.staffed_first_parcels", 0)
    road = Road(market.service, market.admin, market.operations)
    return Trip(
        market, road, seller, hub, last_hub, point, road.rider(), road.desk(hub), road.desk(point)
    )


@dataclass
class Desk:
    """People of support who look at exceptions, and a second one who agrees."""

    trip: Trip

    def person(self) -> Person:
        self.trip.sign_staff_in()
        return self.trip.support()

    def found(self, parcel: str, kind: str, status: str = "open") -> Any:
        path = f"/custody-exceptions?parcel_id={parcel}&kind={kind}&status={status}"
        [item] = done(self.person().get(path))["items"]
        return item

    def resolve(
        self, person: Person, item: Any, ruling: str, resolution: str = "Asked both", **more: Any
    ) -> Any:
        body = {"version": item["version"], "ruling": ruling, "resolution": resolution, **more}
        return person.send("POST", f"/custody-exceptions/{item['id']}/resolve", body)

    def approval(self, asks: Person, agrees: Person, kind: str, subject: str) -> str:
        body = {"kind": kind, "subject_id": subject, "reason": "Spoke to the shop"}
        asked = done(asks.send("POST", "/approvals", body))
        approve = f"/approvals/{asked['id']}/approve"
        done(agrees.send("POST", approve, {"version": asked["version"]}))
        approval: str = asked["id"]
        return approval

    def write(self, person: Person, parcel: str, holder: HolderRef, **changes: Any) -> Any:
        body = {
            "parcel_id": parcel,
            "to_holder": holder.to_wire(),
            "happened_at": self.trip.clock.now().isoformat(),
            "evidence": "The shop's book and a call to both",
            **changes,
        }
        return person.send("POST", "/custody-corrections", body)

    def apply(self, person: Person, correction: Any, approval: str) -> Any:
        path = f"/custody-corrections/{correction['id']}/apply"
        body = {"version": correction["version"], "approval_id": approval}
        return person.send("POST", path, body)

    def correct(self, parcel: str, holder: HolderRef, **changes: Any) -> Any:
        """The whole way, with two people."""
        first, second = self.person(), self.trip.support()
        written = done(self.write(first, parcel, holder, **changes))
        agreed = self.approval(first, second, "correct_holder", written["id"])
        return self.apply(first, written, agreed)


@pytest.fixture
def desk(trip) -> Desk:
    return Desk(trip)


@pytest.fixture
def limits(market):
    market.service.app.state.rate_limiter = LocalRateLimiter(market.service.clock)


@pytest.fixture
def browser(market):
    """Each has an address of its own unless it is given one."""

    def new(address: str | None = None) -> Browser:
        address = address or f"10.0.{next(ADDRESSES) % 250}.{next(ADDRESSES) % 250}"
        return Browser(TestClient(market.service.app, client=(address, 50_000)))

    return new


@pytest.fixture
def buyer(browser, query):
    """Whoever gave the digits of a parcel, in a browser of their own."""

    def new(parcel: str, digits: str = "5678") -> Browser:
        [[number]] = query(f"SELECT tracking_number FROM parcel WHERE id = '{UUID(parcel)}'")  # noqa: S608
        opened: Browser = browser()
        done(opened.open(number, digits))
        return opened

    return new


@pytest.fixture
def post(trip) -> Post:
    """The road's own worker sends real messages as well."""
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    trip.market.set("messages.support_phone", "0712 000 999")
    return post
