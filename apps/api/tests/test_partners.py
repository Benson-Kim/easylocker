from dataclasses import fields

import pytest
from devdb.callers import Caller, settings_for
from fastapi.testclient import TestClient

from app.features.parcels.fakes import FakePartners
from app.features.parcels.wiring import ParcelPartners
from app.main import create_app
from app.partners import parcel_partners, stand_ins
from app.shared.errors import Unavailable

NAMES = [item.name for item in fields(ParcelPartners) if item.name != "sellers"]


@pytest.mark.parametrize("name", NAMES)
def test_outside_development_no_partner_is_invented(name: str) -> None:
    with pytest.raises(Unavailable):
        getattr(parcel_partners(in_development=False), name)(None)


@pytest.mark.parametrize("name", NAMES)
def test_every_partner_has_a_stand_in(name: str) -> None:
    fakes = FakePartners()

    assert getattr(stand_ins(fakes), name)(None) is getattr(fakes, name)


@pytest.mark.parametrize("environment", ["ci", "staging", "production"])
def test_outside_development_nobody_can_book(database, environment: str) -> None:
    app = create_app(settings_for(database, environment=environment))
    with TestClient(app) as client:
        assert Caller(client).get("/parcels").status_code == 401
        with pytest.raises(Unavailable):
            app.state.parcel_partners.quotes(None)
