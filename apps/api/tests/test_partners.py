from typing import get_args
from uuid import uuid4

import pytest

from app.features.approvals.domain import ApprovalKind
from app.features.locations.queries import LocationKind
from app.features.parcels.domain import quote
from app.features.pricing.queries import Service
from app.partners.booking import SERVICES
from app.partners.own_parcels import PARCEL_OF
from app.partners.places import KINDS


@pytest.mark.parametrize("kind", ApprovalKind)
def test_nobody_can_agree_to_a_kind_whose_parcel_is_not_known(kind: ApprovalKind) -> None:
    assert kind.about(uuid4()).kind in PARCEL_OF


def test_every_service_that_is_priced_can_be_booked() -> None:
    assert set(SERVICES) == set(Service)
    assert set(SERVICES.values()) == set(get_args(quote.Service))


@pytest.mark.parametrize("kind", LocationKind)
def test_every_kind_of_place_can_be_shown(kind: LocationKind) -> None:
    assert KINDS[kind].lower() == kind.value
