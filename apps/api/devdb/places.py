from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass, field, replace
from datetime import timedelta
from typing import Any, TypeVar
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy.orm import sessionmaker

from app.consumers import CONSUMERS
from app.features.identity.tables import OrganisationRow, UserRow
from app.features.locations.commands import LocationStep
from app.features.locations.fakes import NothingMissing
from app.features.locations.wiring import START_NEW_TERMS, location_commands
from app.features.parcels.tables import ParcelRow
from app.main import create_app
from app.shared.access import Access, Permission
from app.shared.engine import build_engine, build_sessions
from app.shared.errors import Unauthenticated
from app.shared.request_context import Actor, RequestContext
from app.shared.secret import Secret
from app.shared.uow import Transactions, UnitOfWork
from devdb.callers import Caller, settings_for, stub_sign_in
from devdb.clock import FrozenClock
from devdb.fixtures import Database
from devdb.papers import papers_on_file
from devdb.standing import ALWAYS_FRESH, everybody_stays

T = TypeVar("T")

P = Permission
HOSTING = frozenset({P.LOCATIONS_READ, P.LOCATIONS_MANAGE, P.RATE_CARDS_READ, P.RATE_CARDS_MANAGE})
SELLING = frozenset({P.PARCELS_BOOK})
EVERY_DAY = [{"weekday": weekday, "opens": "00:00", "closes": "00:00"} for weekday in range(7)]
SIZE = {"length_mm": 300, "width_mm": 200, "height_mm": 100, "weight_g": 1000}
NAIROBI = {"latitude": -1.2864, "longitude": 36.8172}


@dataclass
class Directory:
    """What each person may do. Roles that hold the manage permissions for their own organisation
    do not exist yet, so these tests hand permissions out directly."""

    people: dict[UUID, Actor] = field(default_factory=dict)

    def authenticate(self, token: Secret | None) -> Actor:
        caller = stub_sign_in(token)
        if caller.id not in self.people:
            raise Unauthenticated
        return self.people[caller.id]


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
        user, organisation = UUID(caller.user_id), UUID(caller.organisation_id)
        self._enrol(user, organisation, known=organisation_id is not None)
        access = Access(own=frozenset(own), everywhere=frozenset(everywhere))
        person = Actor.person(user, organisation, access=access)
        self.directory.people[user] = replace(person, signed_in_at=ALWAYS_FRESH)
        return caller

    def _enrol(self, user: UUID, organisation: UUID, *, known: bool) -> None:
        now = self.clock.now()
        dates = {"version": 1, "created_at": now, "updated_at": now}
        with self.transactions.sessions.begin() as session:
            session.add(
                UserRow(
                    id=user,
                    email=f"{user.hex}@example.test",
                    full_name="Test Person",
                    status="active",
                    failed_logins=0,
                    **dates,
                )
            )
            if not known:
                session.add(
                    OrganisationRow(
                        id=organisation,
                        kind="carrier",
                        code=organisation.hex[:12],
                        legal_type="business",
                        name="Test Organisation",
                        country="KE",
                        phone="+254712000999",
                        status="active",
                        kyc_level=0,
                        limits={},
                        **dates,
                    )
                )

    def host(self) -> Caller:
        return self.person(HOSTING)

    def seller(self) -> Caller:
        return self.person(SELLING)

    def operations(self) -> Caller:
        return self.person(everywhere=frozenset(Permission))

    def agree_on(self, name: str, value: Any, version: int = 0, **more: Any) -> Any:
        """A setting that takes two people."""
        first, second = self.operations(), self.operations()
        body = {"name": name, "value": value, "version": version, "reason": "For a test", **more}
        asked = done(first.send("POST", "/setting-requests", body))
        path = f"/setting-requests/{asked['id']}/approve"
        return done(second.send("POST", path, {"version": 1}))

    def new_terms(self, location: str, **changes: Any) -> None:
        """Proposed, approved and started today, for a location in service."""
        first, second = self.operations(), self.operations()
        notice = "points.terms_notice_days"
        if done(first.get(f"/settings/{notice}"))["value"]:
            self.agree_on(notice, 0)
        path, today = f"/locations/{location}/terms", self.clock.now().date().isoformat()
        version = done(first.get(path))["version"]
        done(first.send("PUT", path, terms_of(version, **changes, effective_from=today)))
        done(second.send("POST", f"{path}/approve", {"version": version + 1}))
        started = START_NEW_TERMS.run(self.transactions, self.clock)
        assert started == 1  # noqa: S101

    def run(self, work: Callable[[UnitOfWork], T]) -> T:
        context = RequestContext(Actor.system(), uuid4().hex, self.clock)
        with self.transactions.begin(context) as uow:
            return work(uow)

    def parcel(self) -> UUID:
        """A booked parcel for tests of what refers to one. Its contents do not matter."""
        parcel, now = uuid4(), self.clock.now()
        seller = UUID(self.seller().organisation_id)
        row = ParcelRow(
            id=parcel,
            version=1,
            created_at=now,
            updated_at=now,
            organisation_id=seller,
            tracking_number=parcel.hex,
            booked_via="PORTAL",
            recipient_name="Test Recipient",
            recipient_phone="+254712000998",
            length_mm=1,
            width_mm=1,
            height_mm=1,
            weight_g=1,
            contents="Test",
            prohibited_ack_at=now,
            service="STANDARD",
            destination_kind="POINT",
            destination_location_id=uuid4(),
            quote_id=uuid4(),
            price_total=0,
            platform_fee=0,
            currency="KES",
            price_breakdown=[],
            cod_expected=0,
            status="BOOKED",
            holder_kind="SELLER",
            holder_id=seller,
            unconfirmed_handoffs=[],
            failed_attempts=0,
            deadline_paused=timedelta(0),
            deadline_extensions=0,
        )
        with self.transactions.sessions.begin() as session:
            session.add(row)
        return parcel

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
        """An active location with opening hours and terms. Its contract and
        compliance records count as present, because nothing stores them yet."""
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
    app = create_app(
        settings_for(database),
        clock,
        authenticate=directory.authenticate,
        still_hold=everybody_stays,
    )
    engine = build_engine(database.app_url, pool_size=20, max_overflow=0)
    sessions: sessionmaker[Any] = build_sessions(engine)
    with papers_on_file(database), TestClient(app) as client:
        yield Places(client, clock, Transactions(sessions, CONSUMERS), directory)
    engine.dispose()


@pytest.fixture
def places(database: Database, clock: FrozenClock) -> Iterator[Places]:
    yield from places_on(database, clock)
