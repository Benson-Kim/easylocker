from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass, field
from typing import Annotated, Any, TypeVar
from uuid import UUID, uuid4

import pytest
from fastapi import Header
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy.orm import sessionmaker

from app.consumers import CONSUMERS
from app.features.locations.commands import LocationStep
from app.features.locations.fakes import NothingMissing
from app.features.locations.wiring import location_commands
from app.main import create_app
from app.shared.access import Access, Permission
from app.shared.engine import build_engine, build_sessions
from app.shared.http.actor import stub_actor
from app.shared.request_context import Actor, RequestContext
from app.shared.uow import Transactions, UnitOfWork
from devdb.callers import Caller, settings_for
from devdb.clock import FrozenClock
from devdb.fixtures import Database

T = TypeVar("T")

P = Permission
HOSTING = frozenset({P.LOCATIONS_READ, P.LOCATIONS_MANAGE, P.RATE_CARDS_READ, P.RATE_CARDS_MANAGE})
SELLING = frozenset({P.PARCELS_BOOK})
EVERY_DAY = [{"weekday": weekday, "opens": "00:00", "closes": "00:00"} for weekday in range(7)]
SIZE = {"length_mm": 300, "width_mm": 200, "height_mm": 100, "weight_g": 1000}
NAIROBI = {"latitude": -1.2864, "longitude": 36.8172}


@dataclass
class Directory:
    """Who is calling and what they may do, until identity is merged."""

    people: dict[UUID, Actor] = field(default_factory=dict)

    def actor(self, x_stub_user: Annotated[UUID, Header()]) -> Actor:
        return self.people[x_stub_user]


@dataclass
class Places:
    """The running application with people, locations and rate cards to test with."""

    client: TestClient
    clock: FrozenClock
    transactions: Transactions
    directory: Directory

    def person(
        self,
        own: Collection[Permission] = (),
        everywhere: Collection[Permission] = (),
        organisation_id: str | None = None,
    ) -> Caller:
        caller = Caller(self.client, organisation_id)
        user, organisation = UUID(caller.headers["X-Stub-User"]), UUID(caller.organisation_id)
        access = Access(own=frozenset(own), everywhere=frozenset(everywhere))
        self.directory.people[user] = Actor.person(user, organisation, access=access)
        return caller

    def host(self) -> Caller:
        return self.person(HOSTING)

    def seller(self) -> Caller:
        return self.person(SELLING)

    def operations(self) -> Caller:
        return self.person(everywhere=frozenset(Permission))

    def run(self, work: Callable[[UnitOfWork], T]) -> T:
        context = RequestContext(Actor.system(), uuid4().hex, self.clock)
        with self.transactions.begin(context) as uow:
            return work(uow)

    def register(self, host: Caller, **changes: Any) -> Any:
        return done(host.send("POST", "/locations", {**new_location(), **changes}))

    def ready(
        self,
        host: Caller | None = None,
        *,
        max_parcels: int = 10,
        commission: str = "20.00",
        weekly: Any = None,
        **changes: Any,
    ) -> Any:
        """An active location with opening hours and terms. No route can activate one yet,
        because contracts and compliance records do not exist."""
        location = self.register(host or self.host(), **changes)
        path, staff = f"/locations/{location['id']}", self.operations()
        hours = {"version": 1, "weekly": weekly or EVERY_DAY, "exceptions": []}
        done(staff.send("PUT", f"{path}/opening-hours", hours))
        terms = terms_of(max_parcels=max_parcels, commission=commission)
        done(staff.send("PUT", f"{path}/terms", terms))
        step = LocationStep(UUID(location["id"]), 2)
        self.run(lambda uow: location_commands(uow, NothingMissing()).activate(step))
        return staff.get(path).json()

    def publish(self, owner: Caller, rules: Any, **changes: Any) -> Any:
        body = {"name": "Prices", "currency": "KES", "rules": rules, **changes}
        card = done(owner.send("POST", "/rate-cards", body))
        return done(owner.send("POST", f"/rate-cards/{card['id']}/publish", {"version": 1}))


def done(response: Response) -> Any:
    if response.is_error:
        raise AssertionError(response.text)
    return response.json()


def new_location(**changes: Any) -> dict[str, Any]:
    return {
        "kind": "point",
        "location_code": uuid4().hex[:10].upper(),
        "name": "Mama Njeri Shop",
        "address": "Tom Mboya Street",
        "area": "Nairobi CBD",
        "position": NAIROBI,
        "timezone": "Africa/Nairobi",
        "max_parcel": {**SIZE, "length_mm": 600, "weight_g": 10_000},
        **changes,
    }


def terms_of(
    version: int = 0, max_parcels: int = 10, commission: str = "20.00", **changes: Any
) -> dict[str, Any]:
    return {
        "version": version,
        "commission_per_parcel": commission,
        "currency": "KES",
        "max_parcels": max_parcels,
        "max_hold_days": 7,
        "effective_from": "2030-01-01",
        **changes,
    }


def rule(leg_kind: str, price: str, **changes: Any) -> dict[str, Any]:
    return {
        "leg_kind": leg_kind,
        "service": "next_day",
        "weight_from_g": 0,
        "weight_to_g": 5000,
        "price": price,
        **changes,
    }


def places_on(database: Database, clock: FrozenClock) -> Iterator[Places]:
    directory = Directory()
    app = create_app(settings_for(database), clock)
    app.dependency_overrides[stub_actor] = directory.actor
    engine = build_engine(database.app_url, pool_size=20, max_overflow=0)
    sessions: sessionmaker[Any] = build_sessions(engine)
    with TestClient(app) as client:
        yield Places(client, clock, Transactions(sessions, CONSUMERS), directory)
    engine.dispose()


@pytest.fixture
def places(database: Database, clock: FrozenClock) -> Iterator[Places]:
    yield from places_on(database, clock)
