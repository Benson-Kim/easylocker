from dataclasses import dataclass, replace

from device_sim.clock import HOUR_MS, MINUTE_MS
from device_sim.errors import PowerLostError
from device_sim.faults import (
    DropAnswer,
    FailDoorSensor,
    JamLock,
    LosePower,
    Offline,
    OnCalls,
    OpenUncommanded,
    ReplayOldest,
)
from device_sim.journal import PowerCut
from device_sim.messages import CommandReply, DeviceCommand
from device_sim.requests import SyncRequest
from device_sim.scenarios.base import Scenario
from device_sim.stage import (
    APPLIED,
    RESENT,
    UNCONFIRMED,
    WAITS_FOR_HOLDER,
    IssuedCode,
    LockerUnit,
    ParcelUnit,
    Stage,
)
from device_sim.wire import BatchAck, DeviceEvent
from easylocker_rules import CodeEntry


@dataclass(frozen=True)
class _Stored:
    """A parcel waiting in a locker, with the recipient's code armed."""

    parcel: ParcelUnit
    code: IssuedCode
    door: str


def _stored(stage: Stage, locker: LockerUnit, number: int) -> _Stored:
    door = locker.door_holder(number)
    parcel = stage.parcel("IN_LOCKER", door, destination=locker.holder, leg_kind="FINAL")
    locker.controller.cabinet[door.id].contains_item = True
    code = stage.issue([locker], parcel, "HANDOVER", door, parcel.recipient, door.id)
    return _Stored(parcel, code, door.id)


def _take_out(locker: LockerUnit, door: str) -> None:
    locker.controller.cabinet[door].contains_item = False
    locker.controller.close_door(door)


def _events(locker: LockerUnit, kind: str) -> list[DeviceEvent]:
    return [event for event in locker.device.log.events if event.kind == kind]


def deposit_and_pickup(stage: Stage) -> None:
    phone, locker = stage.phone("rider"), stage.locker("locker")
    door = locker.door_holder(1)
    parcel = stage.parcel("IN_TRANSIT", phone.holder, locker.holder, "FINAL")
    deposit = stage.issue([locker], parcel, "DEPOSIT", phone.holder, door, door.id)
    pickup = stage.issue([locker], parcel, "HANDOVER", door, parcel.recipient, door.id)
    stage.at(10)
    locker.controller.enter_code(deposit.entry)
    locker.controller.cabinet[door.id].contains_item = True
    stage.clock.advance(MINUTE_MS)
    locker.controller.close_door(door.id)
    stage.sync(locker)
    stage.at(18)
    locker.controller.enter_code(pickup.entry)
    stage.clock.advance(MINUTE_MS)
    _take_out(locker, door.id)
    stage.sync(locker)
    stage.expect_rest_applied(locker)
    stage.expect_parcel(parcel, "DELIVERED", parcel.recipient)


def unlock_without_answer(stage: Stage) -> None:
    locker = stage.locker("locker")
    door = locker.door(1)
    unlock = locker.platform.unlock(door)
    stage.send(locker, unlock, DropAnswer(OnCalls(1)))
    stage.clock.advance(MINUTE_MS)
    stage.send(locker, locker.platform.ask_door(door))
    stage.clock.advance(MINUTE_MS)
    locker.controller.close_door(door)
    stage.sync(locker)
    stage.expect_command(unlock, "SENT", "OUTCOME_UNKNOWN", "DOOR_OPENED", "DOOR_CLOSED")
    stage.expect_rest_applied(locker)


def door_event_ack_lost(stage: Stage) -> None:
    locker = stage.locker("locker")
    door = locker.door(1)
    unlock = locker.platform.unlock(door)
    stage.send(locker, unlock)
    stage.sync(locker, DropAnswer(OnCalls(1)))
    stage.clock.advance(MINUTE_MS)
    locker.controller.close_door(door)
    stage.sync(locker)
    (opened,), (closed,) = _events(locker, "DOOR_OPENED"), _events(locker, "DOOR_CLOSED")
    stage.expect(opened, APPLIED, RESENT)
    stage.expect(closed, APPLIED)
    stage.expect_command(unlock, "SENT", "ACKED", "DOOR_OPENED", "DOOR_CLOSED")


def unlock_attacks(stage: Stage) -> None:
    locker, other = stage.locker("locker"), stage.locker("other-locker")
    door = locker.door(1)
    genuine = locker.platform.unlock(door)
    replay: ReplayOldest[DeviceCommand, CommandReply] = ReplayOldest(OnCalls(2))
    stage.send(locker, genuine, replay)
    locker.controller.close_door(door)
    stage.clock.advance(HOUR_MS)
    stage.send(locker, locker.platform.ask_door(door), replay)
    stage.send(locker, replace(genuine, expires_at_ms=genuine.expires_at_ms + HOUR_MS))
    stage.send(locker, other.platform.unlock(other.door(1)))
    stage.send(locker, replace(other.platform.unlock(door), device_id=locker.device.device_id))
    late = locker.platform.unlock(door)
    stage.clock.advance(5 * MINUTE_MS)
    stage.send(locker, late)
    stage.sync(locker)
    stage.expect_command(genuine, "SENT", "ACKED", "DOOR_OPENED", "DOOR_CLOSED")
    stage.expect_rest_applied(locker)


COMMANDS_IN_A_BURST = 12


def mass_open(stage: Stage) -> None:
    locker = stage.locker("locker", doors=COMMANDS_IN_A_BURST)
    for number in range(1, COMMANDS_IN_A_BURST + 1):
        stage.clock.advance(1_000)
        stage.send(locker, locker.platform.unlock(locker.door(number), "override"))
    stage.sync(locker)
    stage.expect_rest_applied(locker)


def locker_offline_all_day(stage: Stage) -> None:
    locker = stage.locker("locker")
    waiting = [_stored(stage, locker, number) for number in (1, 2, 3)]
    offline: Offline[SyncRequest, BatchAck] = Offline(
        stage.clock, stage.clock.now_ms(), stage.clock.now_ms() + 24 * HOUR_MS
    )
    for hour, item in zip((9, 13, 17), waiting, strict=True):
        stage.at(hour)
        locker.controller.heartbeat()
        locker.controller.enter_code(item.code.entry)
        stage.clock.advance(MINUTE_MS)
        _take_out(locker, item.door)
        stage.sync(locker, offline)
        stage.expect_parcel(item.parcel, "DELIVERED", item.parcel.recipient)
    stage.at(8, day=1)
    locker.controller.heartbeat()
    stage.sync(locker, offline)
    stage.expect_rest_applied(locker)


def door_left_open(stage: Stage) -> None:
    locker = stage.locker("locker")
    item = _stored(stage, locker, 1)
    stage.at(9)
    locker.controller.enter_code(item.code.entry)
    locker.controller.cabinet[item.door].contains_item = False
    for _ in range(3):
        stage.clock.advance(5 * MINUTE_MS)
        locker.controller.heartbeat()
        stage.sync(locker)
    locker.controller.close_door(item.door)
    stage.sync(locker)
    stage.expect_rest_applied(locker)
    stage.expect_parcel(item.parcel, "DELIVERED", item.parcel.recipient)


def parcel_not_taken(stage: Stage) -> None:
    locker = stage.locker("locker")
    item = _stored(stage, locker, 1)
    stage.at(9)
    locker.controller.enter_code(item.code.entry)
    stage.clock.advance(MINUTE_MS)
    locker.controller.close_door(item.door)
    stage.sync(locker)
    stage.expect_rest_applied(locker)
    stage.expect_parcel(item.parcel, "DISPUTED", locker.door_holder(1))


def code_guessing(stage: Stage) -> None:
    locker = stage.locker("locker")
    item = _stored(stage, locker, 1)
    stage.at(9)
    entry = item.code.entry
    wrong = CodeEntry(f"{(int(entry.code) + 1) % 1_000_000:06d}", entry.phone_suffix)
    for _ in range(5):
        locker.controller.enter_code(wrong)
    locker.controller.lose_power()
    locker.controller.reboot()
    locker.controller.enter_code(entry)
    stage.clock.advance(2 * MINUTE_MS)
    locker.controller.enter_code(entry)
    _take_out(locker, item.door)
    stage.sync(locker)
    stage.expect_rest_applied(locker)
    stage.expect_parcel(item.parcel, "DELIVERED", item.parcel.recipient)


def city_outage(stage: Stage) -> None:
    phone, desk, locker = stage.phone("rider"), stage.desk("shop"), stage.locker("locker")
    in_locker = _stored(stage, locker, 1)
    moving = stage.parcel("IN_TRANSIT", phone.holder, destination=desk.holder)
    code = stage.issue([desk], moving, "HANDOVER", desk.holder, moving.recipient)
    dark: Offline[SyncRequest, BatchAck] = Offline(
        stage.clock, stage.clock.now_ms(), stage.clock.now_ms() + 10 * HOUR_MS
    )
    locker.controller.set_mains(False)
    locker.controller.heartbeat()
    stage.at(10)
    given = stage.move(phone, moving, phone.holder, desk.holder)
    stage.at(13)
    delivered = desk.device.use_code(code.record.grant_id, code.entry).event
    locker.controller.enter_code(in_locker.code.entry)
    _take_out(locker, in_locker.door)
    for unit in (phone, desk, locker):
        stage.sync(unit, dark)
    stage.at(18)
    locker.controller.set_mains(True)
    locker.controller.heartbeat()
    for unit in (locker, desk, phone):
        stage.sync(unit, dark)
    stage.expect(delivered, WAITS_FOR_HOLDER, final=APPLIED)
    stage.expect(given, UNCONFIRMED)
    stage.expect_rest_applied(locker)
    stage.expect_parcel(moving, "DELIVERED", moving.recipient)
    stage.expect_parcel(in_locker.parcel, "DELIVERED", in_locker.parcel.recipient)


def lock_jams(stage: Stage) -> None:
    locker = stage.locker("locker")
    item = _stored(stage, locker, 1)
    stage.break_locker(locker, JamLock(item.door))
    stage.break_locker(locker, JamLock(locker.door(2)))
    stage.at(9)
    locker.controller.enter_code(item.code.entry)
    unlock = locker.platform.unlock(locker.door(2))
    stage.send(locker, unlock)
    stage.sync(locker)
    stage.expect_command(unlock, "SENT", "FAILED")
    stage.expect_rest_applied(locker)
    stage.expect_parcel(item.parcel, "IN_LOCKER", locker.door_holder(1))


def sensor_fails(stage: Stage) -> None:
    locker = stage.locker("locker")
    door = locker.door(1)
    stage.break_locker(locker, FailDoorSensor(door))
    unlock = locker.platform.unlock(door)
    stage.send(locker, unlock)
    locker.controller.close_door(door)
    stage.sync(locker)
    stage.expect_command(unlock, "SENT", "OUTCOME_UNKNOWN")
    stage.expect_rest_applied(locker)


def door_forced(stage: Stage) -> None:
    locker = stage.locker("locker")
    stage.break_locker(locker, OpenUncommanded(locker.door(1)))
    stage.sync(locker)
    stage.expect_rest_applied(locker)


def power_lost_during_pickup(stage: Stage) -> None:
    locker = stage.locker("locker")
    item = _stored(stage, locker, 1)
    stage.at(9)
    stage.break_device(locker, LosePower(PowerCut.AFTER_WRITE, stage.fault_entropy("pickup")))
    try:
        locker.controller.enter_code(item.code.entry)
    except PowerLostError:
        stage.clock.advance(MINUTE_MS)
        locker.controller.reboot()
    stage.sync(locker)
    stage.expect_rest_applied(locker)
    stage.expect_parcel(item.parcel, "IN_LOCKER", locker.door_holder(1))


LOCKER_SCENARIOS = (
    Scenario("locker-deposit-pickup", "A deposit and a pickup by keypad", deposit_and_pickup),
    Scenario(
        "unlock-no-answer", "An unlock is sent and no answer comes", unlock_without_answer, ("C03",)
    ),
    Scenario(
        "door-ack-lost",
        "A door opens and its acknowledgement is lost",
        door_event_ack_lost,
        ("C04",),
    ),
    Scenario(
        "unlock-attacks",
        "Unlock commands are replayed, altered, misdirected, forged and late",
        unlock_attacks,
        ("C05",),
    ),
    Scenario("mass-open", "Twelve unlock commands in twelve seconds", mass_open, ("C41",)),
    Scenario(
        "locker-offline-all-day", "Pickups go on with no uplink", locker_offline_all_day, ("C06",)
    ),
    Scenario("door-left-open", "A door stays open for a quarter hour", door_left_open, ("C07",)),
    Scenario("parcel-not-taken", "A door closes on the parcel", parcel_not_taken, ("C07",)),
    Scenario(
        "code-guessing", "Wrong codes lock the keypad through a reboot", code_guessing, ("C16",)
    ),
    Scenario("city-outage", "Mains and network fail together and return", city_outage, ("C36",)),
    Scenario("lock-jammed", "Two locks do not move", lock_jams),
    Scenario("sensor-failed", "A door opens and its sensor stays silent", sensor_fails),
    Scenario("door-forced", "A door opens with no command", door_forced),
    Scenario(
        "power-lost-during-pickup",
        "Power fails after the code is accepted and before the door moves",
        power_lost_during_pickup,
    ),
)
