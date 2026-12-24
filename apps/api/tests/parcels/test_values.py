from dataclasses import replace
from decimal import Decimal

import pytest

from app.features.parcels.domain import errors
from app.features.parcels.domain.legs import Carrier, ParcelLeg, Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.quote import RuleVersion
from app.features.parcels.domain.refused_goods import CURRENT_LIST, RefusedGoodsAnswer
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Destination,
    Place,
    RecipientSnapshot,
    TrackingNumber,
    parcel_size,
)

INVALID = errors.InvalidParcelDataError
LEG_STATES = ("PLANNED", "ASSIGNED", "IN_PROGRESS", "DONE", "FAILED", "SUPERSEDED")
LEG_COMMANDS = {
    "assign": (lambda leg, at: leg.assign(Carrier("c", "r")), {"PLANNED": "ASSIGNED"}),
    "start": (lambda leg, at: leg.start(at), {"ASSIGNED": "IN_PROGRESS"}),
    "complete": (lambda leg, at: leg.complete(), {"IN_PROGRESS": "DONE"}),
    "fail": (
        lambda leg, at: leg.fail("BREAKDOWN"),
        dict.fromkeys(("PLANNED", "ASSIGNED", "IN_PROGRESS"), "FAILED"),
    ),
    "replace": (
        lambda leg, at: leg.supersede("REASSIGNED"),
        dict.fromkeys(("PLANNED", "ASSIGNED"), "SUPERSEDED"),
    ),
}


@pytest.mark.parametrize("state", LEG_STATES)
@pytest.mark.parametrize("command", LEG_COMMANDS)
def test_every_leg_state_and_command(world, state, command):
    leg = replace(ParcelLeg.plan(world.return_leg(), seq=1, stage=1), status=state)
    act, expected = LEG_COMMANDS[command]
    if state in expected:
        assert act(leg, world.now).status == expected[state]
    else:
        with pytest.raises(errors.IllegalLegTransitionError) as refused:
            act(leg, world.now)
        assert (refused.value.state, refused.value.command) == (state, command)


def test_a_replacement_leg_takes_the_failed_legs_place(world):
    route = Route.planned(world.option().legs).replace_failed("leg-collect", "ACCIDENT", "leg-new")
    assert [(leg.id, leg.seq) for leg in route.legs] == [
        ("leg-collect", 1),
        ("leg-new", 3),
        ("leg-final", 2),
    ]
    with pytest.raises(INVALID):
        route.replace_failed("leg-new", "ACCIDENT", "leg-final")


def test_custody_moves_legs_that_were_skipped_or_never_assigned(world):
    route = Route.planned(world.option().legs)
    skipped = route.picked_up("rider-1", None, world.now).picked_up(
        "rider-2", "leg-final", world.now
    )
    assert [leg.status for leg in skipped.legs] == ["FAILED", "IN_PROGRESS"]
    straight = route.reached(Place("LOCATION", "point-1"), None, world.now)
    assert [leg.status for leg in straight.legs] == ["SUPERSEDED", "DONE"]
    assert route.reached(Place("LOCATION", "elsewhere"), None, world.now) == route


def test_a_new_rider_keeps_the_legs_organisation(world):
    route = Route.planned(world.option().legs).assign("leg-collect", Carrier("carrier-1", "r-1"))
    taken = route.picked_up("r-2", None, world.now)
    assert taken.leg("leg-collect").carrier == Carrier("carrier-1", "r-2")


@pytest.mark.parametrize("amount", ["-1", "0.001", "NaN", "Infinity", "10000000000"])
def test_money_refuses(amount):
    with pytest.raises(INVALID):
        Money(Decimal(amount), "KES")


def test_money():
    assert Money(Decimal("1.5"), "KES") + Money(Decimal(2), "KES") == Money(Decimal("3.50"), "KES")
    assert str(Money(Decimal(1), "KES").amount) == "1.00"
    for wrong in (lambda: Money(1.5, "KES"), lambda: Money(Decimal(1), "kes")):
        with pytest.raises(INVALID):
            wrong()
    with pytest.raises(INVALID):
        Money.zero("KES").covers(Money.zero("RON"))


def test_phone_is_normalised_and_confirmed():
    assert ConfirmedPhone.from_entries("0712 345 678", "254712345678", "KE").e164 == "+254712345678"
    with pytest.raises(errors.PhoneNotConfirmedError):
        ConfirmedPhone.from_entries("0712345678", "0712345679", "KE")
    for entered, country in (("12", "KE"), ("0712345678", "XX")):
        with pytest.raises(INVALID):
            ConfirmedPhone.from_entries(entered, entered, country)
    with pytest.raises(INVALID):
        ConfirmedPhone("0712345678")


def test_contents_need_the_prohibited_items_acceptance(world):
    for accepted in (False, None, "yes"):
        with pytest.raises(errors.ProhibitedItemsNotAcceptedError):
            DeclaredContents.declare(
                "shoes",
                None,
                accepts_prohibited_items_rule=accepted,
                refused_goods=RefusedGoodsAnswer.of(CURRENT_LIST, []),
                now=world.now,
            )
    with pytest.raises(INVALID):
        DeclaredContents(" ", None, world.now)
    with pytest.raises(errors.NaiveTimeError):
        DeclaredContents("shoes", None, world.now.replace(tzinfo=None))


def test_other_values_refuse_bad_input(world):
    number = TrackingNumber.generate(lambda _: 4)
    assert TrackingNumber.parse(f"{number.value[:4]} {number.value[4:]}") == number
    for wrong in (
        lambda: TrackingNumber.parse(number.value[:-1]),
        lambda: TrackingNumber(f"{number.value} "),
        lambda: parcel_size(0, 1, 1, 1),
        lambda: RecipientSnapshot("", ConfirmedPhone("+254712345678")),
        lambda: Destination("POINT"),
        lambda: Destination("DOOR", location_id="point-1"),
        lambda: Destination("LOCKER", "locker-1", "address-1"),
        lambda: RuleVersion("rule-1", 0),
    ):
        with pytest.raises(INVALID):
            wrong()


def test_a_quote_must_add_up_and_connect(world):
    good = world.option()
    collect, final = good.legs
    elsewhere = Place("LOCATION", "elsewhere")
    middle = world.leg("leg-middle", "COLLECT", collect.to_place, elsewhere)
    onward = (collect, replace(middle, kind="LINE_HAUL"), replace(final, from_place=elsewhere))
    assert replace(good, legs=onward).legs == onward
    for wrong in (
        {"total": world.money(249)},
        {"platform_fee": world.money(251)},
        {"price_lines": ()},
        {"legs": ()},
        {"legs": (collect,)},
        {"legs": (final,)},
        {"legs": (collect, replace(final, to_place=elsewhere))},
        {"legs": (collect, replace(final, from_place=elsewhere))},
        {"legs": (collect, replace(final, id=collect.id))},
        {"legs": (replace(collect, kind="FINAL"), replace(final, kind="LINE_HAUL"))},
        {"legs": (replace(collect, kind="FINAL"), final)},
        {"legs": (collect, middle, replace(final, from_place=elsewhere))},
        {"legs": (collect, replace(middle, kind="RETURN"), replace(final, from_place=elsewhere))},
        {"legs": (replace(collect, from_place=elsewhere), final)},
        {"service": "SOMEDAY"},
        {"legs": (collect, replace(final, price=world.money(1, "RON")))},
    ):
        with pytest.raises(INVALID):
            replace(good, **wrong)
