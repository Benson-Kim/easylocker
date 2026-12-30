from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from devdb.identity import done
from sqlalchemy import event, text
from sqlalchemy.exc import OperationalError

from app.features.identity.queries import organisation_status
from app.features.locations.queries import hubs_for
from app.partners import PARCEL_PARTNERS
from app.shared.areas import area_key
from app.shared.errors import Unavailable

CBD, WESTLANDS = "Nairobi CBD", "Westlands"


@pytest.fixture
def session(market):
    with market.service.kernel.transactions.sessions() as session:
        yield session


def test_a_suspension_waits_for_a_booking_that_has_begun(market, session) -> None:
    seller = UUID(market.seller().organisation_id)
    assert organisation_status(session, seller) == "active"

    with market.service.kernel.transactions.sessions() as other:
        shared = "SELECT 1 FROM organisation WHERE id = :id FOR SHARE NOWAIT"
        assert other.scalar(text(shared), {"id": seller}) == 1
        suspending = "SELECT 1 FROM organisation WHERE id = :id FOR UPDATE NOWAIT"
        with pytest.raises(OperationalError):
            other.execute(text(suspending), {"id": seller})


def test_the_number_of_queries_does_not_grow_with_the_places(market, session) -> None:
    places = [market.place(name=f"Shop {number}") for number in range(4)]
    directory = PARCEL_PARTNERS.locations(session, market.service.clock.now())
    counted: list[str] = []
    event.listen(session.get_bind(), "before_cursor_execute", lambda *sent: counted.append(sent[2]))

    one = directory.cards(places[:1])
    first = len(counted)
    cards = directory.cards([*places, str(uuid4())])

    assert len(counted) == first * 2
    assert (set(one), set(cards)) == ({places[0]}, set(places))
    card = cards[places[2]]
    assert (card.kind, card.name, card.status, card.accepts_parcels) == (
        "POINT",
        "Shop 2",
        "ACTIVE",
        True,
    )
    assert (card.opening_hours[0].weekday, card.opening_hours[0].opens) == (0, "00:00")
    assert directory.cards([]) == {}


def test_the_hub_is_the_oldest_active_one_of_the_area_or_its_town(market, session) -> None:
    def hub(area: str) -> str | None:
        found = hubs_for(session, [area]).get(area_key(area))
        return str(found) if found else None

    assert hub(CBD) is None
    first = market.hub(CBD)
    market.service.clock.advance(timedelta(minutes=1))
    second = market.hub(WESTLANDS)
    market.place(area="Kisumu")
    market.service.clock.advance(timedelta(minutes=1))
    market.hub(WESTLANDS)

    assert (hub(" nairobi  cbd"), hub(WESTLANDS), hub("Kilimani")) == (first, second, first)
    assert hub("Kisumu") is None

    version = done(market.operations.get(f"/locations/{second}"))["version"]
    drain = market.operations.send("POST", f"/locations/{second}/drain", {"version": version})
    assert done(drain)["status"] == "inactive"
    session.rollback()
    assert hub(WESTLANDS) not in (second, None)


def test_organisations_have_names_and_riders_have_none_yet(market, session) -> None:
    seller = market.seller("Duka la Pili")
    parties = PARCEL_PARTNERS.parties(session)

    found = parties.organisation_names([seller.organisation_id, str(uuid4())])

    assert found == {seller.organisation_id: "Duka la Pili"}
    assert parties.riders([str(uuid4())]) == {}


def test_a_return_cannot_be_planned_yet(market, session) -> None:
    with pytest.raises(Unavailable):
        PARCEL_PARTNERS.return_legs(session).plan(None)


def test_nobody_is_flagged_yet(session) -> None:
    assert PARCEL_PARTNERS.standings(session).must_prepay("+254712345678") is False
