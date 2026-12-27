from dataclasses import replace
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from devdb.identity import done
from devdb.places import rule
from sqlalchemy import event, text
from sqlalchemy.exc import OperationalError

from app.features.identity.queries import organisation_status
from app.features.locations.queries import hubs_for
from app.features.parcels.adapters import SqlParcels
from app.features.parcels.ports import ReturnNotPricedError
from app.partners import PARCEL_PARTNERS
from app.shared.areas import area_key
from easylocker_rules import Holder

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


def test_the_hub_is_the_oldest_active_one_of_the_area_or_its_town(market, session, query) -> None:
    def hub(area: str) -> str | None:
        found = hubs_for(session, [area], market.service.clock.now()).get(area_key(area))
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
    third = hub(WESTLANDS)
    assert third not in (second, None)

    query(f"DELETE FROM compliance_paper WHERE subject_id = '{third}' RETURNING id")  # noqa: S608
    assert hub(WESTLANDS) == first


def test_organisations_have_names_and_riders_have_none_yet(market, session) -> None:
    seller = market.seller("Duka la Pili")
    parties = PARCEL_PARTNERS.parties(session)

    found = parties.organisation_names([seller.organisation_id, str(uuid4())])

    assert found == {seller.organisation_id: "Duka la Pili"}
    assert parties.riders([str(uuid4())]) == {}


def test_the_way_back_costs_what_a_rate_card_says_and_is_never_free_by_accident(
    market, session
) -> None:
    market.hub(CBD)
    seller, place = market.seller(), market.place(area=WESTLANDS)
    booked = done(seller.send("POST", "/parcels", market.to_point(seller, place)))["id"]
    record = SqlParcels(session, market.service.clock.now).get_for_custody(UUID(booked)).record
    there = replace(record, status="AT_POINT", holder=Holder("LOCATION", place))

    def planned():
        now = market.service.clock.now()
        return PARCEL_PARTNERS.return_legs(session, now).plan(there)

    market.service.clock.advance(timedelta(seconds=1))
    market.publish(rule("collect", "100.00"))
    with pytest.raises(ReturnNotPricedError):
        planned()
    session.rollback()
    market.service.clock.advance(timedelta(seconds=1))
    from_there = {"zone_from": WESTLANDS, "zone_to": CBD}
    market.publish(
        rule("collect", "100.00"),
        rule("return", "90.00"),
        rule("return", "80.00", **from_there),
        rule("return", "70.00", zone_from=CBD, zone_to=WESTLANDS),
    )
    session.rollback()

    leg = planned()

    assert (leg.kind, str(leg.price.amount), leg.price.currency) == ("RETURN", "80.00", "KES")
    assert (leg.from_place.id, leg.to_place.id) == (place, seller.organisation_id)


def test_nobody_is_flagged_yet(session) -> None:
    assert PARCEL_PARTNERS.standings(session).must_prepay("+254712345678") is False
