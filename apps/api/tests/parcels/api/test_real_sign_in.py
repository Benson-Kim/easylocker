"""The parcel routes behind identity's own sign-in, sessions and memberships."""

import pytest
from devdb.callers import settings_for
from devdb.identity import Service, done, refusal
from devdb.partners import stand_ins
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def service(database, clock, fakes):
    app = create_app(settings_for(database), clock, partners=stand_ins(fakes))
    with TestClient(app) as client:
        service = Service(app, client, clock)
        service.create_first_admin()
        service.lift_limits()
        yield service


def test_a_seller_books_once_approved_and_only_their_own_people_change_it(
    service, database, bodies
) -> None:
    admin = service.administrator()
    owner, rival = service.seller(admin), service.seller(admin, "Duka la Pili")
    staff, support = service.join(owner, "seller_staff"), service.join(admin, "support")
    booking = bodies(service.client, owner.organisation_id).booking

    assert refusal(staff.send("POST", "/parcels", booking())) == (409, "seller_not_active")
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE organisation SET status = 'active'")
    address = done(staff.send("POST", "/addresses", {"text": "Shop 4", "area": "Nairobi CBD"}))
    collect = {"version": 0, "address_id": address["id"]}
    refused = staff.send("PUT", "/collection-address", collect)
    assert refusal(refused) == (403, "missing_permission")
    done(owner.send("PUT", "/collection-address", collect))
    path = f"/parcels/{done(staff.send('POST', '/parcels', booking()))['id']}"
    cancel = {"version": 1, "reason": "OTHER"}

    assert done(owner.get(path))["can_cancel"] is True
    assert done(support.get(path))["can_cancel"] is False
    assert refusal(rival.get(path)) == (404, "not_found")
    assert refusal(rival.send("POST", f"{path}/cancel", cancel)) == (404, "not_found")
    assert refusal(support.send("POST", f"{path}/cancel", cancel)) == (403, "missing_permission")
    assert done(owner.send("POST", f"{path}/cancel", cancel))["status"] == "CANCELLED"
    done(staff.send("POST", "/session/sign-out"))
    assert staff.get(path).status_code == 401
