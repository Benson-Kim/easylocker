from dataclasses import dataclass, field
from datetime import timedelta
from itertools import count
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.buyers import Browser
from devdb.crew import Crew, Unit
from devdb.custody import DeviceWorld
from devdb.identity import Person, done
from devdb.market import Market, Trip, opened_market, opened_trip
from devdb.partners import custody_stand_ins
from devdb.places import rule
from devdb.post import Post
from fastapi.testclient import TestClient

from app.features.custody.fakes import FakeCustodyPartners
from app.features.parcels.wiring import parcel_jobs
from app.features.pay_on_delivery.consumers import pay_on_delivery_consumers
from app.features.pay_on_delivery.domain.record import Channel
from app.features.pay_on_delivery.wiring import CHASE_ANSWERS
from app.partners import PARCEL_PARTNERS
from app.partners.payments import AnswerersOfSellers
from app.shared.consumers import Consumers, Lane
from app.shared.rate_limits import LocalRateLimiter
from app.shared.uow import Transactions
from device_sim.payloads import HolderRef
from easylocker_rules import Grant
from worker.delivery import LaneWorker

ADDRESSES = count(1)


@pytest.fixture
def market(database, clock):
    with opened_market(database, clock) as market:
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


@pytest.fixture
def trip(market) -> Trip:
    return opened_trip(market)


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
