from dataclasses import replace
from datetime import timedelta

import pytest

from app.features.parcels.domain.facts import ConfirmedPair
from app.features.parcels.domain.parcel import Parcel
from easylocker_rules import Decision

HOUR = timedelta(hours=1)


@pytest.fixture
def carried(field):
    """Held by rider 1, bound for the point."""
    parcel = field.ready()
    field.move(parcel, "COLLECT", field.rider)
    parcel.pull_events()
    return parcel


def handover(field, from_holder, handover_id, at, grant_id="grant-1"):
    return field.event("HANDOVER", from_holder, field.recipient, handover_id, at, grant_id=grant_id)


def test_a_shop_offline_all_day(field, carried):
    nine, eleven, five = (field.now + n * HOUR for n in (1, 3, 9))
    hand_in = field.event("TRANSFER", field.rider, field.point, "h-1", nine)

    first = field.report(carried, field.device(field.rider), hand_in, nine)
    assert (first.outcome, first.flags) == ("APPLY", ("UNCONFIRMED",))
    assert (carried.status, carried.holder) == ("AT_POINT", field.point)
    assert carried.liable_holder == field.rider

    shop = field.device(field.point)
    second = field.report(carried, shop, hand_in, five)
    assert second.outcome == "DUPLICATE"
    assert carried.liable_holder == field.point
    assert carried.record.unconfirmed == ()

    given = field.report(
        carried, shop, handover(field, field.point, "h-2", eleven), five, purpose="HANDOVER"
    )
    assert given.outcome == "APPLY"
    assert (carried.status, carried.holder) == ("DELIVERED", field.recipient)
    assert carried.record.delivery.delivered_at == eleven
    delivered = carried.pull_events()[-1]
    assert (delivered.header.occurred_at, delivered.header.recorded_at) == (eleven, five)


def test_b_later_event_arrives_first(field, carried):
    eight, ten, noon = (field.now + n * HOUR for n in (0, 2, 4))
    onward = field.event("TRANSFER", field.hub, field.other_rider, "h-2", ten)
    second_phone = field.device(field.other_rider)
    before = carried.record

    assert field.report(carried, second_phone, onward, ten).outcome == "PENDING"
    assert carried.record is before

    to_desk = field.event("TRANSFER", field.rider, field.hub, "h-1", eight)
    assert field.report(carried, field.device(field.rider), to_desk, noon).outcome == "APPLY"
    assert (carried.status, carried.holder) == ("AT_HUB", field.hub)

    assert field.report(carried, second_phone, onward, noon).outcome == "APPLY"
    assert (carried.status, carried.holder) == ("IN_TRANSIT", field.other_rider)


def test_c_two_shops_claim_one_parcel(field, carried):
    shop_x = replace(field.point, id="shop-x")
    to_y = field.event("TRANSFER", field.rider, field.point, "h-y", field.now)
    to_x = field.event("TRANSFER", field.rider, shop_x, "h-x", field.now)

    assert field.report(carried, field.device(field.point), to_y, field.now).outcome == "APPLY"
    settled = carried.record
    assert field.report(carried, field.device(shop_x), to_x, field.now).outcome == "PENDING"
    assert carried.record is settled
    assert carried.holder == field.point


def test_d_one_code_two_devices(field, carried):
    phone_1, phone_2 = (field.device(field.point, name) for name in ("phone-1", "phone-2"))
    arrive = field.event("TRANSFER", field.rider, field.point, "h-0", field.now)
    field.report(carried, phone_1, arrive, field.now)
    first = handover(field, field.point, "h-1", field.now + HOUR)
    again = handover(field, field.point, "h-2", field.now + 2 * HOUR)
    later = field.now + 3 * HOUR

    assert field.report(carried, phone_1, first, later, purpose="HANDOVER").outcome == "APPLY"
    settled = carried.record
    second = field.report(carried, phone_2, again, later, purpose="HANDOVER")
    assert (second.outcome, second.reason) == ("CONFLICT", "GRANT_REUSED")
    assert carried.record is settled


def test_e_lost_phone(field, carried):
    phone = field.device(field.rider, status_at_receipt="REVOKED", revoked_at_sequence=210)
    settled = carried.record
    for sequence in range(211, 220):
        event = field.event("TRANSFER", field.rider, field.hub, f"h-{sequence}", field.now)
        decision = field.report(carried, phone, event, field.now, sequence=sequence)
        assert (decision.outcome, decision.reason) == ("CONFLICT", "REVOKED_DEVICE")
    assert carried.record is settled

    seen_before_the_loss = field.event("TRANSFER", field.rider, field.hub, "h-210", field.now)
    assert field.report(carried, phone, seen_before_the_loss, field.now, sequence=210).outcome == (
        "APPLY"
    )
    assert carried.holder == field.hub


def test_f_paper(field):
    desk = field.device(field.hub)
    yesterday, morning = field.now, field.now + 22 * HOUR
    parcels = [field.ready(parcel_id=f"parcel-{number}") for number in range(12)]
    for parcel in parcels:
        field.move(parcel, "COLLECT", field.rider)
        parcel.pull_events()
    assert len({parcel.id for parcel in parcels}) == 12

    for parcel in parcels:
        event = field.event(
            "MANUAL", field.rider, field.hub, f"line-{parcel.id}", yesterday, parcel_id=parcel.id
        )
        assert field.report(parcel, desk, event, morning, paper=True).outcome == "APPLY"
        moved = parcel.pull_events()[0]
        assert moved.header.parcel_id == parcel.id
        assert moved.manual
        assert moved.movement == "TRANSFER"
        assert (moved.header.occurred_at, moved.header.recorded_at) == (yesterday, morning)
    assert {(parcel.status, parcel.holder) for parcel in parcels} == {("AT_HUB", field.hub)}


def test_put_back_inside_and_outside_the_dispute_window(field):
    for late, outcome in ((timedelta(minutes=5), "APPLY"), (2 * HOUR, "CONFLICT")):
        parcel = Parcel(field.record("DELIVERED"))
        at = field.now + late
        event = field.event("PUT_BACK", field.recipient, field.point, field.new_id("h"), at)
        shop = field.device(field.point, "device-point")
        assert field.report(parcel, shop, event, at).outcome == outcome
        assert parcel.status == ("DISPUTED" if outcome == "APPLY" else "DELIVERED")


def test_a_repeat_from_the_same_holder_keeps_the_liability(field, carried):
    hand_in = field.event("TRANSFER", field.rider, field.point, "h-1", field.now)
    field.report(carried, field.device(field.rider), hand_in, field.now)
    settled = carried.record

    spare = field.device(field.rider, "spare-phone")
    repeat = field.report(carried, spare, hand_in, field.now)
    assert (repeat.outcome, repeat.flags) == ("DUPLICATE", ())
    assert carried.record is settled
    assert carried.liable_holder == field.rider


def test_a_code_spent_twice_under_one_handover_id_is_a_conflict(field, carried):
    phone_1, phone_2 = (field.device(field.point, name) for name in ("phone-1", "phone-2"))
    arrive = field.event("TRANSFER", field.rider, field.point, "h-0", field.now)
    field.report(carried, phone_1, arrive, field.now)
    given = handover(field, field.point, "h-1", field.now)
    field.report(carried, phone_1, given, field.now, purpose="HANDOVER")
    settled = carried.record

    second = field.report(carried, phone_2, given, field.now, purpose="HANDOVER")
    assert (second.outcome, second.reason) == ("CONFLICT", "GRANT_REUSED")
    assert carried.record is settled


def test_paper_confirms_a_hand_off_already_reported_by_the_rider(field, carried):
    hand_in = field.event("TRANSFER", field.rider, field.hub, "line-1", field.now)
    field.report(carried, field.device(field.rider), hand_in, field.now)
    keyed = replace(hand_in, kind="MANUAL")
    decision = field.report(carried, field.device(field.hub), keyed, field.now, paper=True)
    assert decision.outcome == "DUPLICATE"
    assert carried.liable_holder == field.hub


def test_a_clock_set_back_does_not_move_the_delivery_earlier(field, carried):
    shop = field.device(field.point)
    arrive = field.event("TRANSFER", field.rider, field.point, "h-0", field.now + HOUR)
    field.report(carried, shop, arrive, field.now + HOUR)
    given = handover(field, field.point, "h-1", field.now)
    decision = field.report(carried, shop, given, field.now + 2 * HOUR, purpose="HANDOVER")
    assert (decision.outcome, decision.flags) == ("APPLY", ("CLOCK_SUSPECT",))
    assert carried.record.delivery.delivered_at == field.now + HOUR


def test_two_open_hand_offs_with_one_id_are_told_apart(field):
    parcel = Parcel(field.record("IN_TRANSIT"))
    first, second = (
        field.move(parcel, "TRANSFER", to, flags=("UNCONFIRMED",), handover_id="h-1")
        for to in (field.hub, field.other_rider)
    )
    pair = Decision("DUPLICATE", flags=("CONFIRMS_PAIR",), reported_by="RECEIVING")
    parcel.confirm_handover(ConfirmedPair(second, pair), field.now)
    assert [item.to_holder for item in parcel.record.unconfirmed] == [first.to_holder]
