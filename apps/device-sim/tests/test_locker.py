from dataclasses import replace

import pytest

from device_sim.clock import DAY_MS, HOUR_MS, MINUTE_MS
from device_sim.errors import PowerLostError
from device_sim.faults import FailDoorSensor, JamLock, LosePower, OpenUncommanded
from device_sim.journal import PowerCut
from device_sim.stage import IssuedCode, LockerUnit, ParcelUnit, Stage
from easylocker_rules import CodeEntry


@pytest.fixture
def stage() -> Stage:
    return Stage("locker")


@pytest.fixture
def locker(stage: Stage) -> LockerUnit:
    return stage.locker("locker", doors=8)


def kinds(locker: LockerUnit) -> list[str]:
    return [event.kind for event in locker.device.log.events]


def pickup(stage: Stage, locker: LockerUnit, number: int = 1) -> tuple[ParcelUnit, IssuedCode, str]:
    door = locker.door_holder(number)
    parcel = stage.parcel("IN_LOCKER", door)
    locker.controller.cabinet[door.id].contains_item = True
    code = stage.issue([locker], parcel, "HANDOVER", door, parcel.recipient, door.id)
    return parcel, code, door.id


class Flow:
    """One use of door 1, by a rider putting a parcel in or a recipient taking it out."""

    def __init__(self, stage: Stage, locker: LockerUnit, purpose: str, *, takes: bool = True):
        self.stage, self.locker, self.purpose, self.takes = stage, locker, purpose, takes
        door = locker.door_holder(1)
        self.door = door.id
        if purpose == "DEPOSIT":
            phone = stage.phone("rider")
            self.parcel = stage.parcel("IN_TRANSIT", phone.holder, leg_kind="FINAL")
            self.code = stage.issue([locker], self.parcel, "DEPOSIT", phone.holder, door, self.door)
        else:
            self.parcel, self.code, _ = pickup(stage, locker)

    def enter(self) -> None:
        self.locker.controller.enter_code(self.code.entry)

    def shut(self) -> None:
        """What people do with the door does not depend on the controller having power."""
        compartment = self.locker.controller.cabinet[self.door]
        if compartment.is_open and self.takes:
            compartment.contains_item = self.purpose == "DEPOSIT"
        self.locker.controller.close_door(self.door)


FLOWS = {
    "deposit": ("DEPOSIT", True, False),
    "pickup": ("HANDOVER", True, False),
    "left-inside": ("HANDOVER", False, False),
    "jam": ("HANDOVER", True, True),
}


@pytest.mark.parametrize("shut_before_boot", [False, True], ids=["shut-later", "shut-in-the-dark"])
@pytest.mark.parametrize("sensor", [True, False], ids=["sensor", "no-sensor"])
@pytest.mark.parametrize("point", list(PowerCut), ids=lambda point: point.value)
@pytest.mark.parametrize("flow_name", FLOWS)
def test_no_power_cut_loses_where_the_parcel_is(
    flow_name: str, point: PowerCut, sensor: bool, shut_before_boot: bool
) -> None:
    purpose, takes, jammed = FLOWS[flow_name]
    cuts = 0
    for writes_before in range(20):
        stage = Stage(f"cut-{flow_name}-{point.value}-{writes_before}")
        locker = stage.locker("locker", has_occupancy_sensor=sensor)
        flow = Flow(stage, locker, purpose, takes=takes)
        if jammed:
            JamLock(flow.door).apply(locker.controller)
        cut = locker.device.flash.arm_cut(point, stage.fault_entropy("cut"), writes_before)
        for act in (flow.enter, flow.shut):
            try:
                act()
            except PowerLostError:
                if shut_before_boot:
                    flow.shut()
                locker.controller.reboot()
        cuts += cut.fired
        if not cut.fired:
            break
        flow.shut()
        stage.sync(locker)
        inside = locker.controller.cabinet[flow.door].contains_item
        holder = stage.server.parcel(flow.parcel.parcel_id).holder
        unknown = "CONTENTS_UNKNOWN" in kinds(locker)
        assert (holder.kind == "COMPARTMENT") is inside or unknown or (not sensor and not takes)
        assert not (sensor and unknown)
    assert cuts >= 2


def test_power_can_fail_again_while_the_first_cut_is_being_repaired(
    stage: Stage, locker: LockerUnit
) -> None:
    flow = Flow(stage, locker, "DEPOSIT")
    flow.enter()
    locker.controller.lose_power()
    flow.shut()
    for writes_before in (0, 0, 1):
        locker.device.reboot()
        LosePower(PowerCut.MID_WRITE, stage.fault_entropy("again"), writes_before).apply(
            locker.device
        )
        original, locker.device.reboot = locker.device.reboot, lambda: None
        try:
            with pytest.raises(PowerLostError):
                locker.controller.reboot()
        finally:
            locker.device.reboot = original
    locker.controller.reboot()
    assert kinds(locker).count("DEPOSIT") == 1


def test_a_deposit_points_at_its_own_door_events(stage: Stage, locker: LockerUnit) -> None:
    phone, door = stage.phone("rider"), locker.door_holder(1)
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    code = stage.issue([locker], parcel, "DEPOSIT", phone.holder, door, door.id)
    locker.controller.enter_code(code.entry)
    locker.controller.cabinet[door.id].contains_item = True
    locker.controller.close_door(door.id)
    assert kinds(locker) == ["CODE_ACCEPTED", "DOOR_OPENED", "DOOR_CLOSED", "DEPOSIT"]
    assert locker.device.log.events[-1].payload["door"] == {
        "opened_sequence": 2,
        "closed_sequence": 3,
        "occupied": True,
    }


def test_a_door_closed_on_nothing_is_no_deposit(stage: Stage, locker: LockerUnit) -> None:
    phone, door = stage.phone("rider"), locker.door_holder(1)
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    code = stage.issue([locker], parcel, "DEPOSIT", phone.holder, door, door.id)
    locker.controller.enter_code(code.entry)
    locker.controller.close_door(door.id)
    assert kinds(locker) == ["CODE_ACCEPTED", "DOOR_OPENED", "DOOR_CLOSED"]


def test_a_deposit_finishes_after_a_reboot_with_the_door_open(
    stage: Stage, locker: LockerUnit
) -> None:
    phone, door = stage.phone("rider"), locker.door_holder(1)
    parcel = stage.parcel("IN_TRANSIT", phone.holder)
    code = stage.issue([locker], parcel, "DEPOSIT", phone.holder, door, door.id)
    locker.controller.enter_code(code.entry)
    locker.controller.lose_power()
    locker.controller.cabinet[door.id].contains_item = True
    locker.controller.close_door(door.id)
    locker.controller.reboot()
    assert kinds(locker) == [
        "CODE_ACCEPTED",
        "DOOR_OPENED",
        "DOOR_CLOSED",
        "DEPOSIT",
        "HEARTBEAT",
    ]


def test_the_code_is_accepted_on_record_before_the_door_moves(
    stage: Stage, locker: LockerUnit
) -> None:
    _, code, door = pickup(stage, locker)
    LosePower(PowerCut.MID_WRITE, stage.fault_entropy("x")).apply(locker.device)
    with pytest.raises(PowerLostError):
        locker.controller.enter_code(code.entry)
    assert not locker.controller.cabinet[door].is_open
    locker.controller.reboot()
    assert kinds(locker) == ["HEARTBEAT"]
    assert locker.controller.enter_code(code.entry).opened == "OPENED"
    assert kinds(locker)[1:] == ["CODE_ACCEPTED", "DOOR_OPENED", "HANDOVER"]


def test_a_pickup_cut_off_after_the_door_moved_is_found_at_boot(
    stage: Stage, locker: LockerUnit
) -> None:
    _, code, door = pickup(stage, locker)
    LosePower(PowerCut.BEFORE_WRITE, stage.fault_entropy("x"), writes_before=1).apply(locker.device)
    with pytest.raises(PowerLostError):
        locker.controller.enter_code(code.entry)
    assert locker.controller.cabinet[door].is_open
    locker.controller.reboot()
    assert kinds(locker) == ["CODE_ACCEPTED", "DOOR_OPENED", "HANDOVER", "HEARTBEAT"]
    opened = locker.device.log.events[1].payload
    assert (opened["cause"], opened["grant_id"]) == ("FOUND_AT_BOOT", code.record.grant_id)
    locker.controller.cabinet[door].contains_item = False
    locker.controller.close_door(door)
    locker.controller.lose_power()
    locker.controller.reboot()
    assert kinds(locker)[4:] == ["DOOR_CLOSED", "HEARTBEAT"]


def test_a_jam_never_says_delivered_and_nothing_else_opens(
    stage: Stage, locker: LockerUnit
) -> None:
    _, code, door = pickup(stage, locker)
    JamLock(door).apply(locker.controller)
    assert locker.controller.enter_code(code.entry).opened == "LOCK_DID_NOT_MOVE"
    assert kinds(locker) == ["CODE_ACCEPTED", "OPEN_FAILED"]
    _, other, _ = pickup(stage, locker, 2)
    assert locker.controller.enter_code(other.entry).opened == "OPENED"


@pytest.mark.parametrize("purpose", ["DEPOSIT", "HANDOVER"])
def test_a_code_behind_a_silent_sensor_ends_in_contents_unknown(
    stage: Stage, locker: LockerUnit, purpose: str
) -> None:
    flow = Flow(stage, locker, purpose)
    FailDoorSensor(flow.door).apply(locker.controller)
    assert locker.controller.enter_code(flow.code.entry).opened == "DOOR_NOT_SEEN_OPEN"
    assert kinds(locker) == ["CODE_ACCEPTED", "OPEN_FAILED", "CONTENTS_UNKNOWN"]


def test_a_lock_that_did_not_move_is_the_only_failure(stage: Stage, locker: LockerUnit) -> None:
    door = locker.door(1)
    JamLock(door).apply(locker.controller)
    reply = locker.controller.exchange(locker.platform.unlock(door))
    assert (reply.outcome, reply.reason, reply.door) == ("FAILED", "LOCK_DID_NOT_MOVE", "CLOSED")
    assert not locker.controller.cabinet[door].is_open


def test_a_silent_sensor_is_reported_as_unknown_not_as_a_jam(
    stage: Stage, locker: LockerUnit
) -> None:
    door = locker.door(1)
    FailDoorSensor(door).apply(locker.controller)
    reply = locker.controller.exchange(locker.platform.unlock(door))
    assert (reply.outcome, reply.reason) == ("UNKNOWN", "DOOR_NOT_SEEN_OPEN")
    assert locker.controller.cabinet[door].is_open
    assert kinds(locker) == ["OPEN_FAILED"]


def test_a_command_cut_off_after_the_pulse_is_unknown_and_linked_to_the_open_door(
    stage: Stage, locker: LockerUnit
) -> None:
    door = locker.door(1)
    command = locker.platform.unlock(door)
    LosePower(PowerCut.BEFORE_WRITE, stage.fault_entropy("x"), writes_before=1).apply(locker.device)
    with pytest.raises(PowerLostError):
        locker.controller.exchange(command)
    locker.controller.reboot()
    again = locker.controller.exchange(command)
    assert (again.outcome, again.first_outcome, again.door) == ("REPEATED", "UNKNOWN", "OPEN")
    opened = locker.device.log.events[0]
    assert opened.kind == "DOOR_OPENED"
    assert (opened.payload["cause"], opened.payload["command_id"]) == (
        "FOUND_AT_BOOT",
        command.command_id,
    )


def test_a_command_on_an_open_door_does_not_forget_the_deposit(
    stage: Stage, locker: LockerUnit
) -> None:
    flow = Flow(stage, locker, "DEPOSIT")
    flow.enter()
    assert locker.controller.exchange(locker.platform.unlock(flow.door)).outcome == "ACKED"
    flow.shut()
    assert kinds(locker)[-1] == "DEPOSIT"


def test_another_code_on_an_open_door_leaves_the_first_on_record(
    stage: Stage, locker: LockerUnit
) -> None:
    Flow(stage, locker, "DEPOSIT").enter()
    Flow(stage, locker, "DEPOSIT").enter()
    unknown = [e.payload for e in locker.device.log.events if e.kind == "CONTENTS_UNKNOWN"]
    assert [payload["reason"] for payload in unknown] == ["ANOTHER_CODE_USED"]


def test_a_door_opened_by_force_raises_tamper(locker: LockerUnit) -> None:
    OpenUncommanded(locker.door(3)).apply(locker.controller)
    assert kinds(locker) == ["DOOR_OPENED", "TAMPER"]
    assert locker.device.log.events[0].payload["cause"] == "UNCOMMANDED"


def test_a_command_acts_once_even_after_a_reboot(stage: Stage, locker: LockerUnit) -> None:
    door = locker.door(1)
    command = locker.platform.unlock(door)
    assert locker.controller.exchange(command).outcome == "ACKED"
    locker.controller.close_door(door)
    locker.controller.lose_power()
    locker.controller.reboot()
    again = locker.controller.exchange(command)
    assert (again.outcome, again.first_outcome, again.door) == ("REPEATED", "ACKED", "CLOSED")
    assert not locker.controller.cabinet[door].is_open


def test_a_command_cut_off_by_power_loss_never_acts_later(stage: Stage, locker: LockerUnit) -> None:
    door = locker.door(1)
    command = locker.platform.unlock(door)
    LosePower(PowerCut.AFTER_WRITE, stage.fault_entropy("x")).apply(locker.device)
    with pytest.raises(PowerLostError):
        locker.controller.exchange(command)
    locker.controller.reboot()
    again = locker.controller.exchange(command)
    assert (again.outcome, again.first_outcome, again.reason, again.door) == (
        "REPEATED",
        "UNKNOWN",
        "INTERRUPTED",
        "CLOSED",
    )
    assert not locker.controller.cabinet[door].is_open


def test_commands_that_must_not_open_a_door(stage: Stage, locker: LockerUnit) -> None:
    door = locker.door(1)
    other = stage.locker("other")
    command = locker.platform.unlock(door)
    refused = {
        "BAD_SIGNATURE": replace(command, compartment_id=locker.door(2)),
        "WRONG_DEVICE": replace(command, device_id=other.device.device_id).signed_with(
            locker.platform.signing_key
        ),
        "UNKNOWN_COMPARTMENT": locker.platform.unlock("nowhere"),
        "EXPIRED": locker.platform.unlock(door, ttl_ms=0),
    }
    for reason, attempt in refused.items():
        reply = locker.controller.exchange(attempt)
        assert (reply.outcome, reply.reason) == ("REFUSED", reason)
        assert reply.is_signed_by(locker.device.public_key)
    assert kinds(locker) == []
    assert locker.controller.cabinet.seen_open() == ()


def test_setting_the_clock_back_does_not_revive_a_command(stage: Stage, locker: LockerUnit) -> None:
    old = locker.platform.unlock(locker.door(1))
    stage.clock.advance(HOUR_MS)
    locker.controller.exchange(locker.platform.ask_door(locker.door(1)))
    locker.device.clock.shift(-HOUR_MS)
    assert locker.controller.exchange(old).reason == "EXPIRED"


def test_a_burst_of_commands_is_capped_and_raises_one_alarm(
    stage: Stage, locker: LockerUnit
) -> None:
    replies = [
        locker.controller.exchange(locker.platform.unlock(locker.door(number)))
        for number in range(1, 9)
    ]
    assert [reply.outcome for reply in replies] == ["ACKED"] * 6 + ["REFUSED"] * 2
    assert kinds(locker).count("TAMPER") == 1
    stage.clock.advance(MINUTE_MS)
    late = locker.controller.exchange(locker.platform.unlock(locker.door(8)))
    assert late.outcome == "ACKED"


def test_a_burst_of_unlocks_does_not_block_the_door_query(stage: Stage, locker: LockerUnit) -> None:
    for number in range(1, 8):
        locker.controller.exchange(locker.platform.unlock(locker.door(number)))
    reply = locker.controller.exchange(locker.platform.ask_door(locker.door(1)))
    assert (reply.outcome, reply.door) == ("DOOR_REPORT", "OPEN")


def test_door_queries_have_a_limit_of_their_own(stage: Stage, locker: LockerUnit) -> None:
    outcomes = [
        locker.controller.exchange(locker.platform.ask_door(locker.door(1))).outcome
        for _ in range(61)
    ]
    assert outcomes == ["DOOR_REPORT"] * 60 + ["REFUSED"]
    assert kinds(locker) == []


def test_wrong_codes_lock_the_keypad_through_a_power_cut(stage: Stage, locker: LockerUnit) -> None:
    _, code, _ = pickup(stage, locker)
    wrong = CodeEntry("0000", code.entry.phone_suffix)
    for _ in range(5):
        assert locker.controller.enter_code(wrong).outcome == "WRONG_CODE"
    locker.controller.lose_power()
    locker.controller.reboot()
    assert locker.controller.enter_code(code.entry).outcome == "KEYPAD_LOCKED"
    stage.clock.advance(MINUTE_MS)
    assert locker.controller.enter_code(code.entry).outcome == "ACCEPTED"


def test_the_battery_carries_two_days_and_then_the_controller_stops(
    stage: Stage, locker: LockerUnit
) -> None:
    locker.controller.set_mains(False)
    stage.clock.advance(DAY_MS)
    beat = locker.controller.heartbeat()
    assert (beat.payload["battery_pct"], beat.payload["mains"]) == (50, False)
    stage.clock.advance(DAY_MS)
    with pytest.raises(PowerLostError):
        locker.controller.heartbeat()
    locker.controller.set_mains(True)
    locker.controller.reboot()
    assert locker.device.log.events[-1].payload["booted"] is True


def test_without_an_occupancy_sensor_nothing_is_claimed(stage: Stage) -> None:
    locker = stage.locker("plain", has_occupancy_sensor=False)
    _, code, door = pickup(stage, locker)
    locker.controller.enter_code(code.entry)
    locker.controller.close_door(door)
    assert kinds(locker) == ["CODE_ACCEPTED", "DOOR_OPENED", "HANDOVER", "DOOR_CLOSED"]
    assert locker.device.log.events[-1].payload["occupied"] is None
