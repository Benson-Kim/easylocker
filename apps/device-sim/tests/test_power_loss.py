import pytest

from device_sim.audit import find_defects
from device_sim.clock import MINUTE_MS
from device_sim.device import SimulatedDevice
from device_sim.entropy import SeededEntropy
from device_sim.errors import PowerLostError, WrongReporterError
from device_sim.faults import LosePower
from device_sim.journal import PowerCut
from device_sim.payloads import Heartbeat
from device_sim.stage import Stage
from device_sim.wire import EventBatch

BEAT = Heartbeat(battery_pct=80, mains=False, unsynced=0)


@pytest.mark.parametrize("seed", range(20))
def test_random_power_cuts_lose_no_reported_event_and_reuse_no_number(seed: int) -> None:
    stage = Stage(f"power-{seed}")
    unit = stage.phone("phone")
    dice = stage.fault_entropy("cuts")
    reported: dict[int, str] = {}
    sent: dict[int, str] = {}
    cuts = checked = 0
    for step in range(60):
        if dice.below(3) == 0:
            point = list(PowerCut)[dice.below(3)]
            LosePower(point, dice.child(str(step)), writes_before=dice.below(2)).apply(unit.device)
        try:
            event = unit.device.record("HEARTBEAT", BEAT, idempotency_key=f"beat-{step}")
            assert event.sequence not in reported
            reported[event.sequence] = event.hash
            if dice.below(4) == 0:
                stage.sync(unit)
        except PowerLostError:
            cuts += 1
            with pytest.raises(PowerLostError):
                unit.device.record("HEARTBEAT", BEAT)
            unit.device.reboot()
        for _, batch in stage.received[checked:]:
            for event in batch.events:
                assert sent.setdefault(event.sequence, event.hash) == event.hash
        checked = len(stage.received)
        stored = {event.sequence: event.hash for event in unit.device.log.events}
        assert reported.items() <= stored.items()
        assert list(stored) == list(range(1, len(stored) + 1))
    assert cuts > 3
    unit.device.reboot()
    stage.sync(unit)
    everything = EventBatch("all", unit.device.device_id, 0, tuple(unit.device.log.events))
    keys = {unit.device.device_id: unit.device.public_key}
    assert find_defects([(stage.clock.now_ms(), everything)], keys) == set()
    assert unit.device.log.acknowledged_through == unit.device.log.last_sequence


@pytest.mark.parametrize(
    ("point", "kept"),
    [(PowerCut.BEFORE_WRITE, 1), (PowerCut.MID_WRITE, 1), (PowerCut.AFTER_WRITE, 2)],
)
def test_asking_again_with_the_same_key_writes_the_event_once(point: PowerCut, kept: int) -> None:
    stage = Stage("retry")
    device = stage.phone("phone").device
    device.record("HEARTBEAT", BEAT)
    LosePower(point, stage.fault_entropy("cut")).apply(device)
    with pytest.raises(PowerLostError):
        device.record("HEARTBEAT", BEAT, idempotency_key="again")
    device.reboot()
    assert device.log.last_sequence == kept
    stage.clock.advance(MINUTE_MS)
    event = device.record("HEARTBEAT", BEAT, idempotency_key="again")
    assert event.sequence == device.log.last_sequence == 2


def test_every_length_of_torn_write_is_dropped() -> None:
    stage = Stage("torn")
    device = stage.phone("phone").device
    device.record("HEARTBEAT", BEAT)
    whole = device.flash.content
    device.record("HEARTBEAT", BEAT)
    full = device.flash.content
    for length in range(len(whole), len(full)):
        device.flash.replace_content(full[:length])
        device.reboot()
        assert device.log.last_sequence == 1
        assert device.flash.content == whole


def logged(count: int) -> SimulatedDevice:
    device = Stage("damage").phone("phone").device
    for _ in range(count):
        device.record("HEARTBEAT", BEAT)
    return device


@pytest.mark.parametrize("line", range(5))
@pytest.mark.parametrize("place", [0, 40, -1], ids=["checksum", "text", "newline"])
def test_one_changed_byte_in_a_stored_record_stops_the_device_and_cuts_nothing(
    line: int, place: int
) -> None:
    device = logged(5)
    records = device.flash.content.splitlines(keepends=True)
    broken = bytearray(records[line])
    broken[place] ^= 1
    records[line] = bytes(broken)
    device.flash.replace_content(b"".join(records))
    device.reboot()
    assert device.stop_reason == "LOG_DAMAGED"
    assert device.flash.content == b"".join(records)
    with pytest.raises(WrongReporterError):
        device.record("HEARTBEAT", BEAT)


def test_a_cut_in_the_middle_of_a_write_leaves_part_of_the_record() -> None:
    whole = len(logged(2).flash.content) - len(logged(1).flash.content)
    for draw in range(20):
        device = logged(1)
        before = len(device.flash.content)
        LosePower(PowerCut.MID_WRITE, SeededEntropy(str(draw))).apply(device)
        with pytest.raises(PowerLostError):
            device.record("HEARTBEAT", BEAT)
        assert 0 < len(device.flash.content) - before < whole


@pytest.mark.parametrize("point", [PowerCut.BEFORE_WRITE, PowerCut.MID_WRITE])
def test_an_event_that_was_not_stored_is_not_in_the_log_before_the_reboot(
    point: PowerCut,
) -> None:
    device = logged(1)
    LosePower(point, SeededEntropy("cut")).apply(device)
    with pytest.raises(PowerLostError):
        device.record("HEARTBEAT", BEAT)
    assert device.log.last_sequence == 1


def test_a_late_lower_answer_does_not_take_the_mark_back() -> None:
    device = logged(3)
    device.log.acknowledge(3)
    device.log.acknowledge(1)
    assert device.log.acknowledged_through == 3
    device.reboot()
    assert device.log.acknowledged_through == 3
