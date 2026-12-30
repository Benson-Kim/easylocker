import re
from collections.abc import Callable
from dataclasses import fields, is_dataclass, replace
from typing import Any
from uuid import UUID, uuid4, uuid5

import pytest
from devdb.callers import Caller, settings_for, stub_sign_in
from devdb.limits import NoLimits
from devdb.partners import stand_ins
from devdb.telling import NobodyIsTold
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.features.identity.adapters.repositories import SqlOrganisations
from app.features.identity.domain.organisation import (
    LegalType,
    Organisation,
    OrganisationStatus,
)
from app.features.identity.domain.roles import OrganisationKind, Role, access_of
from app.features.parcels.adapters import SqlCollectionAddresses, SqlParcelHistory, SqlParcels
from app.features.parcels.consumers import parcel_consumers
from app.features.parcels.domain.collection_address import CollectionAddress
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.refused_goods import CURRENT_LIST
from app.features.parcels.domain.values import Destination, TrackingNumber
from app.features.parcels.events import PARCEL_CHANGED
from app.features.parcels.fakes import LOCKER, PICKUP_AREA, POINT, FakePartners
from app.features.parcels.tables import AddressRow
from app.main import create_app
from app.shared.consumers import Consumer, Consumers
from app.shared.request_context import Actor, RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret

PHONE = "+254712345678"
WORLD_ID = re.compile(
    r"(seller|rider|hub|point|compartment|parcel|operator|address|locker|quote|rule|carrier|leg"
    r"|device|case|ops|payment|handover)-[a-z0-9-]+"
)
LISTENER = Consumer("tests.follow_parcel", (PARCEL_CHANGED,), lambda message, work: None)
IDS = UUID("8d5a6c0e-7a0b-4a4b-9e3c-0d6a3f0b9a11")


def signed_in_with_roles(token: Secret | None) -> Actor:
    """Believes the caller about who they are, and gives what the registry gives their role."""
    actor = stub_sign_in(token)
    roles = [Role(actor.role)] if actor.role else []
    return replace(actor, access=access_of(roles, OrganisationKind.SELLER))


def register(uow: Any, organisation_id: str) -> None:
    """An active seller, unless it is there already."""
    organisations, seller_id = SqlOrganisations(uow.session), UUID(organisation_id)
    if organisations.find(Scope.organisation(seller_id), seller_id) is None:
        business = Organisation.register(
            seller_id,
            OrganisationKind.SELLER,
            f"S-{organisation_id}",
            LegalType.BUSINESS,
            "Mama Mboga",
            "KE",
            PHONE,
            uow.context.now(),
        )
        business.status = OrganisationStatus.ACTIVE
        organisations.add(business)
        uow.session.flush()
        collect_from(uow, seller_id)


def collect_from(uow: Any, seller_id: UUID, area: str | None = PICKUP_AREA) -> None:
    """Gives the seller a collection address, or another one."""
    now, places = uow.context.now(), SqlCollectionAddresses(uow.session)
    address = AddressRow(
        id=uuid4(),
        organisation_id=seller_id,
        free_text="Shop 4, Tom Mboya Street",
        area=area,
        created_at=now,
        updated_at=now,
    )
    uow.session.add(address)
    uow.session.flush()
    current = places.of(seller_id)
    if current is None:
        places.add(CollectionAddress(str(uuid4()), str(seller_id), str(address.id)), now)
    else:
        places.save(current.moved_to(str(address.id)), current.version, now)


class Seller(Caller):
    """Someone signed in for a seller, with the stand-in partners behind the API."""

    def __init__(
        self, client: TestClient, fakes: FakePartners, clock: Any, role: str = "seller_admin"
    ) -> None:
        super().__init__(client)
        self.role = role
        self.fakes, self.clock = fakes, clock

    def colleague(self, role: str) -> "Seller":
        other = Seller(self.client, self.fakes, self.clock, role)
        other.organisation_id = self.organisation_id
        return other

    def offer(self, destination: Destination | None = None, **changes: Any) -> Any:
        place = destination or Destination("POINT", location_id=POINT)
        return self.fakes.quotes.offer(self.organisation_id, place, self.clock.now(), **changes)

    def booking(self, option: Any = None, **changes: Any) -> dict[str, Any]:
        option = option or self.offer()
        place = option.destination
        return {
            "quote_id": option.quote_id,
            "option_id": "next-day",
            "destination": {
                "kind": place.kind,
                "location_id": place.location_id,
                "address_id": place.address_id,
            },
            "recipient": {
                "name": "Achieng Otieno",
                "phone": {"number": "0712345678", "confirmation": PHONE},
                "email": "achieng@example.org",
            },
            "size": {"length_mm": 300, "width_mm": 200, "height_mm": 100, "weight_g": 1500},
            "contents": "Leather shoes",
            "declared_value": "3000.00",
            "accepts_prohibited_items_rule": True,
            "refused_goods": {"list_version": CURRENT_LIST, "contains": []},
            "pay_on_delivery": "0",
            **changes,
        }

    def book(self, option: Any = None, **changes: Any) -> Any:
        response = self.send("POST", "/parcels", self.booking(option, **changes))
        assert response.status_code == 201, response.text
        return response.json()

    def address(self, text: str = "Third floor, Moi Avenue", **changes: Any) -> Any:
        response = self.send(
            "POST",
            "/addresses",
            {"text": text, "landmark": "Blue gate", "area": "Nairobi CBD", **changes},
        )
        assert response.status_code == 201, response.text
        return response.json()

    def recipient(self, **changes: Any) -> Any:
        body = {
            "name": "Achieng Otieno",
            "phone": {"number": "0712345678", "confirmation": "0712345678"},
            **changes,
        }
        response = self.send("POST", "/recipients", body)
        assert response.status_code == 201, response.text
        return response.json()


@pytest.fixture
def fakes() -> FakePartners:
    return FakePartners()


@pytest.fixture
def api(database, clock, fakes) -> FastAPI:
    partners = stand_ins(fakes)
    return create_app(
        settings_for(database),
        clock,
        consumers=Consumers([*parcel_consumers(partners, lambda uow: NobodyIsTold()), LISTENER]),
        partners=partners,
        authenticate=signed_in_with_roles,
        rate_limiter=NoLimits(),
    )


@pytest.fixture
def bodies(fakes, clock) -> Callable[[TestClient, str], Seller]:
    """Builds requests for a seller who signs in some other way."""

    def make(client: TestClient, organisation_id: str) -> Seller:
        made = Seller(client, fakes, clock)
        made.organisation_id = organisation_id
        return made

    return make


@pytest.fixture
def sign_in(api, fakes, clock) -> Callable[[TestClient], Seller]:
    def start(client: TestClient) -> Seller:
        seller = Seller(client, fakes, clock)
        context = RequestContext(Actor.system(), "request-1", clock)
        with api.state.kernel.transactions.begin(context) as uow:
            register(uow, seller.organisation_id)
        return seller

    return start


@pytest.fixture
def seller(client, sign_in) -> Seller:
    return sign_in(client)


@pytest.fixture
def rival(client, sign_in) -> Seller:
    return sign_in(client)


@pytest.fixture
def begin(client, api, clock) -> Callable[..., Any]:
    def start(organisation_id: str | None = None) -> Any:
        organisation = UUID(organisation_id) if organisation_id else uuid4()
        actor = Actor.person(uuid4(), organisation, role="seller_admin")
        context = RequestContext(actor, "request-1", clock)
        return api.state.kernel.transactions.begin(context)

    return start


def with_real_ids(value: Any, named: dict[str, str], salt: str) -> Any:
    """The domain tests name things "rider-1". Storage takes UUIDs."""
    if isinstance(value, str):
        if WORLD_ID.fullmatch(value):
            return named.get(value) or str(uuid5(IDS, salt + value))
        return value
    if isinstance(value, tuple):
        return tuple(with_real_ids(item, named, salt) for item in value)
    if is_dataclass(value) and not isinstance(value, type):
        parts = {
            item.name: with_real_ids(getattr(value, item.name), named, salt)
            for item in fields(value)
            if item.init
        }
        return replace(value, **parts)
    return value


@pytest.fixture
def real(world) -> Callable[..., Any]:
    """A stored parcel in any state, with ids the database takes and a number of its own."""
    count = iter(range(1, 10_000))

    def make(status: str, seller_id: str | None = None, **options: Any) -> Any:
        salt = str(next(count))
        named = {
            "seller-1": seller_id or str(uuid4()),
            "point-1": POINT,
            "locker-1": LOCKER,
            **options.pop("named", {}),
        }
        digits = iter(int(d) for d in f"{salt:0>4}" * 8)
        number = TrackingNumber.generate(lambda _: next(digits))
        record = with_real_ids(world.record(status, **options), named, salt)
        return replace(record, tracking_number=number)

    return make


@pytest.fixture
def store(begin) -> Callable[[Any], Any]:
    def keep(record: Any, *events: Any) -> Any:
        with begin(record.seller_organisation_id) as uow:
            register(uow, record.seller_organisation_id)
            if record.destination.address_id:
                uow.session.add(
                    AddressRow(
                        id=UUID(record.destination.address_id),
                        organisation_id=UUID(record.seller_organisation_id),
                        free_text="Third floor",
                        created_at=record.booked_at,
                        updated_at=record.booked_at,
                    ),
                )
                uow.session.flush()
            SqlParcels(uow.session, uow.context.now).add(Parcel(record))
            SqlParcelHistory(uow.session, uow.context).append(events)
        return record

    return keep
