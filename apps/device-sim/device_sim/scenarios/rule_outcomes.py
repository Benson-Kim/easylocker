"""Outcomes and kinds of the custody rule that no fault leads to by itself."""

from device_sim.clock import HOUR_MS, MINUTE_MS
from device_sim.payloads import Manual, Movement, TakeCustody
from device_sim.scenarios.base import Scenario
from device_sim.stage import APPLIED, CONFIRMS, RESENT, Stage, conflict


def code_past_its_offline_cap(stage: Stage) -> None:
    desk = stage.desk("shop")
    parcel = stage.parcel("AT_POINT", desk.holder, destination=desk.holder)
    code = stage.issue(
        [desk], parcel, "HANDOVER", desk.holder, parcel.recipient, offline_cap_ms=HOUR_MS
    )
    event = desk.device.use_code(code.record.grant_id, code.entry).event
    stage.clock.advance(2 * HOUR_MS)
    stage.sync(desk)
    stage.expect(event, conflict("BAD_GRANT"))
    stage.expect_parcel(parcel, "AT_POINT", desk.holder)


def movement_after_delivery(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    parcel = stage.parcel("DELIVERED", phone.holder)
    event = stage.move(phone, parcel, phone.holder, shop)
    stage.sync(phone)
    stage.expect(event, conflict("AFTER_TERMINAL"))
    stage.expect_parcel(parcel, "DELIVERED", phone.holder)


def pickup_of_a_disputed_parcel(stage: Stage) -> None:
    desk = stage.desk("shop")
    parcel = stage.parcel("DISPUTED", desk.holder, destination=desk.holder)
    code = stage.issue([desk], parcel, "HANDOVER", desk.holder, parcel.recipient)
    event = desk.device.use_code(code.record.grant_id, code.entry).event
    stage.sync(desk)
    stage.expect(event, conflict("WRONG_STATE"))
    stage.expect_parcel(parcel, "DISPUTED", desk.holder)


def wrong_phone(stage: Stage) -> None:
    owner, borrowed, shop = stage.phone("owner"), stage.phone("borrowed"), stage.location()
    parcel = stage.parcel("IN_TRANSIT", owner.holder)
    movement = Movement(
        parcel_id=parcel.parcel_id,
        leg_id=parcel.leg_id,
        from_holder=owner.holder,
        to_holder=shop,
        handover_id=parcel.handover_id,
    )
    event = borrowed.device.record_unchecked("TRANSFER", movement.to_wire())
    stage.sync(borrowed)
    stage.expect(event, conflict("WRONG_DEVICE"))
    stage.expect_parcel(parcel, "IN_TRANSIT", owner.holder)


def return_to_the_seller(stage: Stage) -> None:
    desk, phone = stage.desk("shop"), stage.phone("rider")
    parcel = stage.parcel("AT_POINT", desk.holder, leg_kind="RETURN")
    code = stage.issue([phone], parcel, "RETURN", phone.holder, parcel.seller)
    movement = Movement(
        parcel_id=parcel.parcel_id,
        leg_id=parcel.leg_id,
        from_holder=desk.holder,
        to_holder=phone.holder,
        handover_id=parcel.handover_id,
    )
    taken = phone.device.record("RETURN", movement)
    given = desk.device.record("RETURN", movement)
    stage.clock.advance(HOUR_MS)
    returned = phone.device.use_code(code.record.grant_id, code.entry).event
    stage.sync(phone)
    stage.sync(desk)
    stage.expect(taken, APPLIED, confirmed=True)
    stage.expect(given, CONFIRMS)
    stage.expect(returned, APPLIED)
    stage.expect_parcel(parcel, "RETURNED", parcel.seller)


def platform_takes_custody(stage: Stage) -> None:
    hub, shop = stage.operations("operations"), stage.location()
    parcel = stage.parcel("EXPIRED", shop)
    event = hub.device.record(
        "TAKE_CUSTODY",
        TakeCustody(
            parcel_id=parcel.parcel_id,
            leg_id=None,
            from_holder=shop,
            to_holder=hub.holder,
            handover_id=stage.entropy.uuid(),
            approver_ids=(stage.entropy.uuid(), stage.entropy.uuid()),
            reason="nobody collected it",
        ),
    )
    stage.sync(hub)
    stage.expect(event, APPLIED)
    stage.expect_parcel(parcel, "IN_CUSTODY", hub.holder)


def rider_to_rider(stage: Stage) -> None:
    first, second = stage.phone("rider-1"), stage.phone("rider-2")
    parcel = stage.parcel("IN_TRANSIT", first.holder)
    code = stage.issue([second], parcel, "TRANSFER", first.holder, second.holder)
    event = second.device.use_code(code.record.grant_id, code.entry).event
    stage.sync(second)
    stage.expect(event, APPLIED)
    stage.expect_parcel(parcel, "IN_TRANSIT", second.holder)


def two_devices_of_one_desk(stage: Stage) -> None:
    phone, hub = stage.phone("rider"), stage.location()
    first, second = stage.desk("desk-1", at=hub), stage.desk("desk-2", at=hub)
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    received = stage.move(first, parcel, phone.holder, hub)
    again = stage.move(second, parcel, phone.holder, hub)
    stage.sync(first)
    stage.sync(second)
    stage.expect(received, APPLIED)
    stage.expect(again, RESENT)
    stage.expect_parcel(parcel, "AT_HUB", hub)


def paper_confirmed_by_the_rider(stage: Stage) -> None:
    phone, desk = stage.phone("rider"), stage.desk("desk")
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    given = stage.move(phone, parcel, phone.holder, desk.holder)
    ticked_at_ms = stage.clock.now_ms()
    stage.clock.advance(20 * MINUTE_MS)
    keyed = desk.device.record(
        "MANUAL",
        Manual(
            parcel_id=parcel.parcel_id,
            leg_id=parcel.leg_id,
            from_holder=phone.holder,
            to_holder=desk.holder,
            handover_id=parcel.handover_id,
            keyed_by=stage.entropy.uuid(),
            paper_code=parcel.paper_code,
            stated_at_ms=ticked_at_ms,
        ),
    )
    stage.sync(desk)
    stage.sync(phone)
    stage.expect(keyed, APPLIED, confirmed=True)
    stage.expect(given, CONFIRMS)
    stage.expect_parcel(parcel, "AT_HUB", desk.holder)


RULE_SCENARIOS = (
    Scenario(
        "code-past-offline-cap",
        "A code used offline reaches the server after its cap",
        code_past_its_offline_cap,
    ),
    Scenario(
        "after-delivery", "A hand-off is reported for a delivered parcel", movement_after_delivery
    ),
    Scenario(
        "disputed-pickup", "A code is used for a disputed parcel", pickup_of_a_disputed_parcel
    ),
    Scenario("wrong-phone", "A phone reports a hand-off between two others", wrong_phone),
    Scenario("return-to-seller", "A parcel goes back to its seller", return_to_the_seller),
    Scenario("take-custody", "The platform takes an unclaimed parcel", platform_takes_custody),
    Scenario("rider-to-rider", "One rider passes a parcel on with a code", rider_to_rider),
    Scenario(
        "same-desk-twice", "Two devices of one desk report one hand-in", two_devices_of_one_desk
    ),
    Scenario(
        "paper-confirmed",
        "A paper entry and the rider's phone report one hand-in",
        paper_confirmed_by_the_rider,
    ),
)
