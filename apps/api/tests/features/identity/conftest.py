from collections.abc import Iterator

import pytest
from devdb.callers import settings_for
from devdb.clock import FrozenClock
from devdb.fixtures import Database
from devdb.identity import Person, Service
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def limited(database: Database, clock: FrozenClock) -> Iterator[Service]:
    """With its real limits, and no Redis to count in."""
    app = create_app(settings_for(database), clock)
    with TestClient(app) as client:
        service = Service(app, client, clock)
        service.create_first_admin()
        yield service


@pytest.fixture
def service(limited: Service) -> Service:
    limited.lift_limits()
    return limited


@pytest.fixture
def admin(service: Service) -> Person:
    return service.administrator()


@pytest.fixture
def member(service: Service, admin: Person) -> Person:
    return service.member(admin)


@pytest.fixture
def seller(service: Service, admin: Person) -> Person:
    return service.seller(admin)


@pytest.fixture
def rival(service: Service, admin: Person) -> Person:
    return service.seller(admin, "Duka la Pili")


@pytest.fixture
def let_in_anyway(database):
    """Makes an invited person a member, as was possible for staff before it was refused."""

    def let_in(member_id: str) -> None:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute(
                "UPDATE organisation_member SET status = 'active', invited_name = NULL,"
                " invited_phone = NULL WHERE id = %s",
                (member_id,),
            )

    return let_in
