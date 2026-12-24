from device_sim.clock import MINUTE_MS
from device_sim.payloads import Heartbeat, Manual
from device_sim.scenarios.base import Scenario
from device_sim.stage import (
    APPLIED,
    CONFIRMS,
    UNCONFIRMED,
    WAITS_FOR_HOLDER,
    ParcelUnit,
    Stage,
    Unit,
    applied,
    conflict,
)
from device_sim.wire import DeviceEvent

PHONE_HEARTBEAT = Heartbeat(battery_pct=80, mains=False, unsynced=0)


def shop_offline_all_day(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.desk("shop")
    parcel = stage.parcel("IN_TRANSIT", phone.holder, destination=shop.holder)
    code = stage.issue([shop], parcel, "HANDOVER", shop.holder, parcel.recipient)
    stage.at(9)
    given = stage.move(phone, parcel, phone.holder, shop.holder)
    received = stage.move(shop, parcel, phone.holder, shop.holder)
    stage.sync(phone)
    stage.at(11)
    delivered = shop.device.use_code(code.record.grant_id, code.entry).event
    stage.at(17)
    stage.sync(shop)
    stage.expect(given, UNCONFIRMED)
    stage.expect(received, CONFIRMS)
    stage.expect(delivered, APPLIED)
    stage.expect_parcel(parcel, "DELIVERED", parcel.recipient)


def later_event_arrives_first(stage: Stage) -> None:
    first, second = stage.phone("rider-1"), stage.phone("rider-2")
    desk = stage.location()
    parcel = stage.parcel("IN_TRANSIT", first.holder)
    stage.at(8)
    dropped = stage.move(first, parcel, first.holder, desk)
    stage.at(10)
    picked_up = stage.move(second, parcel, desk, second.holder, stage.entropy.uuid())
    stage.sync(second)
    stage.at(12)
    stage.sync(first)
    stage.expect(picked_up, WAITS_FOR_HOLDER, final=APPLIED)
    stage.expect(dropped, UNCONFIRMED)
    stage.expect_parcel(parcel, "IN_TRANSIT", second.holder)


def two_shops_claim_one_parcel(stage: Stage) -> None:
    phone, shop_x, shop_y = stage.phone("rider"), stage.desk("shop-x"), stage.desk("shop-y")
    parcel = stage.parcel("IN_TRANSIT", phone.holder, destination=shop_y.holder)
    stage.at(9)
    wrong = stage.move(shop_x, parcel, phone.holder, shop_x.holder, stage.entropy.uuid())
    stage.at(10)
    right = stage.move(shop_y, parcel, phone.holder, shop_y.holder)
    given = stage.move(phone, parcel, phone.holder, shop_y.holder)
    stage.at(11)
    stage.sync(shop_y)
    stage.sync(phone)
    stage.at(12)
    stage.sync(shop_x)
    stage.close_pending_window()
    stage.expect(right, APPLIED)
    stage.expect(given, CONFIRMS)
    stage.expect(wrong, WAITS_FOR_HOLDER, final=conflict("NOT_HOLDER"))
    stage.expect_parcel(parcel, "AT_POINT", shop_y.holder)


def one_code_two_devices(stage: Stage) -> None:
    point = stage.location()
    first, second = stage.desk("point-1", at=point), stage.desk("point-2", at=point)
    parcel = stage.parcel("AT_POINT", point, destination=point)
    code = stage.issue([first, second], parcel, "HANDOVER", point, parcel.recipient)
    stage.at(10)
    real = first.device.use_code(code.record.grant_id, code.entry).event
    stage.at(11)
    again = second.device.use_code(code.record.grant_id, code.entry).event
    stage.at(18)
    stage.sync(first)
    stage.sync(second)
    stage.expect(real, APPLIED)
    stage.expect(again, conflict("GRANT_REUSED"))
    stage.expect_parcel(parcel, "DELIVERED", parcel.recipient)


SEEN_BEFORE_THE_LOSS = 210
SENT_AFTER_THE_LOSS = 9


def lost_phone(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    parcels = [stage.parcel("IN_TRANSIT", phone.holder) for _ in range(SENT_AFTER_THE_LOSS)]
    for _ in range(SEEN_BEFORE_THE_LOSS):
        stage.clock.advance(2 * MINUTE_MS)
        phone.device.record("HEARTBEAT", PHONE_HEARTBEAT)
    stage.at(14)
    stage.sync(phone)
    stage.expect_rest_applied(phone)
    stage.set_status(phone, "REVOKED")
    for parcel in parcels:
        stage.clock.advance(10 * MINUTE_MS)
        event = stage.move(phone, parcel, phone.holder, shop)
        stage.expect(event, conflict("REVOKED_DEVICE"))
        stage.expect_parcel(parcel, "IN_TRANSIT", phone.holder)
    stage.at(20)
    stage.sync(phone)


PAPER_PARCELS = 12


def _key_in(stage: Stage, desk: Unit, parcel: ParcelUnit, by: Unit, at_ms: int) -> DeviceEvent:
    return desk.device.record(
        "MANUAL",
        Manual(
            parcel_id=parcel.parcel_id,
            leg_id=parcel.leg_id,
            from_holder=by.holder,
            to_holder=desk.holder,
            handover_id=parcel.handover_id,
            keyed_by=stage.entropy.uuid(),
            paper_code=parcel.paper_code,
        ),
        occurred_at_ms=at_ms,
    )


def _paper_day(stage: Stage, *, heartbeat_first: bool) -> None:
    phone, desk = stage.phone("rider"), stage.desk("desk")
    parcels = [stage.parcel("IN_TRANSIT", phone.holder) for _ in range(PAPER_PARCELS)]
    stage.at(15)
    ticked_at_ms = [stage.clock.now_ms() + minute * MINUTE_MS for minute in range(PAPER_PARCELS)]
    stage.at(8, day=1)
    if heartbeat_first:
        stage.expect(desk.device.record("HEARTBEAT", PHONE_HEARTBEAT), APPLIED)
    outcome = applied("CLOCK_SUSPECT") if heartbeat_first else APPLIED
    for parcel, at_ms in zip(parcels, ticked_at_ms, strict=True):
        stage.expect(_key_in(stage, desk, parcel, phone, at_ms), outcome)
        stage.expect_parcel(parcel, "AT_HUB", desk.holder)
    stage.sync(desk)


def paper_day(stage: Stage) -> None:
    _paper_day(stage, heartbeat_first=False)


def paper_day_after_heartbeat(stage: Stage) -> None:
    _paper_day(stage, heartbeat_first=True)


WORKED_EXAMPLES = (
    Scenario(
        "example-a-shop-offline",
        "A shop is offline all day; its half of the hand-in and a delivery arrive at 17:00",
        shop_offline_all_day,
        ("C17",),
        "A",
    ),
    Scenario(
        "example-b-later-first",
        "The second hand-off reaches the server before the first",
        later_event_arrives_first,
        ("C17",),
        "B",
    ),
    Scenario(
        "example-c-two-claims",
        "Two shops claim the same parcel",
        two_shops_claim_one_parcel,
        ("C29",),
        "C",
    ),
    Scenario(
        "example-d-one-code-twice",
        "One code is used at two offline devices of the same point",
        one_code_two_devices,
        ("C29",),
        "D",
    ),
    Scenario(
        "example-e-lost-phone",
        "A phone is revoked at sequence 210 and later sends 211 to 219",
        lost_phone,
        ("C31",),
        "E",
    ),
    Scenario(
        "example-f-paper",
        "Twelve parcels received on paper are keyed in the next morning",
        paper_day,
        (),
        "F",
    ),
    Scenario(
        "paper-after-heartbeat",
        "As example F, but the desk's device sent a heartbeat before the paper was keyed in",
        paper_day_after_heartbeat,
    ),
)
