from collections.abc import Iterator
from uuid import uuid4

import pytest
from devdb.callers import settings_for
from devdb.clock import FrozenClock
from devdb.fixtures import Database
from devdb.identity import Person, Service, done
from devdb.places import new_location, rule, terms_of
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def service(database: Database, clock: FrozenClock) -> Iterator[Service]:
    app = create_app(settings_for(database), clock)
    with TestClient(app) as client:
        running = Service(app, client, clock)
        running.create_first_admin()
        running.lift_limits()
        yield running


def test_real_sign_ins_run_a_point_from_registration_to_the_platform_fee(service: Service) -> None:
    admin = service.administrator()
    operations: Person = service.join(admin, "operations")
    maintenance = service.join(admin, "maintenance")
    seller = service.seller(admin)

    body = new_location(host_organisation_id=seller.organisation_id)
    location = done(operations.send("POST", "/locations", body))
    path = f"/locations/{location['id']}"

    done(operations.send("PUT", f"{path}/terms", terms_of()))
    assert maintenance.get(path).status_code == 200
    assert maintenance.send("PATCH", path, {"version": 1, "name": "Mine"}).status_code == 403
    assert seller.get(path).status_code == 403
    assert seller.get("/destinations").status_code == 200

    fee = {
        "kind": "platform",
        "name": "Fee",
        "currency": "KES",
        "rules": [rule("platform_fee", "10.00")],
    }
    card = done(admin.send("POST", "/rate-cards", fee))
    assert card["organisation_id"] == admin.organisation_id
    assert seller.send("POST", "/rate-cards", fee).status_code == 403

    change = {"version": 0, "value": 48}
    saved = done(operations.send("PUT", "/settings/capacity.reservation_hours", change))
    assert saved["value"] == 48
    history = done(admin.get("/settings/capacity.reservation_hours/history"))["items"]
    assert history[0]["changed_by"] == operations.session()["person"]["id"]
    assert operations.get(f"/locations/{uuid4()}").status_code == 404
