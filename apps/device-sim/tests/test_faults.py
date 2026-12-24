from collections.abc import Callable

import pytest

from device_sim.audit import Defect
from device_sim.clock import HOUR_MS, MINUTE_MS
from device_sim.errors import WrongReporterError
from device_sim.faults import (
    Always,
    Chance,
    Delay,
    DropAnswer,
    DropRequest,
    Duplicate,
    FailDoorSensor,
    JamLock,
    KeepTalkingWhenRevoked,
    LinkFault,
    LosePower,
    LoseStoredEvent,
    Offline,
    OnCalls,
    Reorder,
    ReplayOldest,
    RestoreStorage,
    ShiftClock,
    SkipSequence,
    TamperStoredEvent,
    clone_device,
)
from device_sim.journal import PowerCut
from device_sim.payloads import Heartbeat
from device_sim.stage import Stage, Unit
from device_sim.wire import DeviceEvent

BEAT = Heartbeat(battery_pct=80, mains=False, unsynced=0)


def beats(stage: Stage, unit: Unit, count: int) -> None:
    for _ in range(count):
        stage.clock.advance(MINUTE_MS)
        unit.device.record("HEARTBEAT", BEAT)


def play(
    link_faults: Callable[[Stage], list[LinkFault]] = lambda stage: [],
    before_third: Callable[[Unit], None] = lambda unit: None,
) -> tuple[Stage, Unit]:
    """Six heartbeats sent in batches of two, with a fault set after the second."""
    stage = Stage("faults")
    unit = stage.phone("phone")
    beats(stage, unit, 2)
    before_third(unit)
    beats(stage, unit, 4)
    stage.sync(unit, *link_faults(stage), batch_size=2)
    return stage, unit


def arrived(stage: Stage) -> list[list[int]]:
    return [[event.sequence for event in batch.events] for _, batch in stage.received]


def bodies(unit: Unit) -> list[dict]:
    return [event.to_wire() for event in unit.device.log.events]


CLEAN_STAGE, CLEAN_UNIT = play()


def test_without_faults_nothing_is_wrong() -> None:
    assert CLEAN_STAGE.defects() == set()
    assert arrived(CLEAN_STAGE) == [[1, 2], [3, 4], [5, 6]]
    assert CLEAN_UNIT.device.log.acknowledged_through == 6


@pytest.mark.parametrize(
    ("faults", "expected", "acknowledged"),
    [
        (lambda s: [DropAnswer(OnCalls(3))], [[1, 2], [3, 4], [5, 6]], 4),
        (lambda s: [Duplicate(OnCalls(2))], [[1, 2], [3, 4], [3, 4], [5, 6]], 6),
        (lambda s: [Reorder(OnCalls(1))], [[3, 4], [1, 2], [5, 6]], 0),
        (lambda s: [Offline(s.clock, 0, s.clock.now_ms() + 1)], [], 0),
    ],
    ids=["drop-answer", "duplicate", "reorder", "offline"],
)
def test_link_faults_change_only_the_delivery(faults, expected, acknowledged) -> None:
    stage, unit = play(faults)
    assert bodies(unit) == bodies(CLEAN_UNIT)
    assert arrived(stage) == expected
    assert unit.device.log.acknowledged_through == acknowledged


def test_delay_changes_only_the_time_of_arrival() -> None:
    stage, unit = play(lambda s: [Delay(OnCalls(2), s.clock, by_ms=5_000)])
    clean = [at_ms for at_ms, _ in CLEAN_STAGE.received]
    assert [at_ms for at_ms, _ in stage.received] == [clean[0], clean[1] + 5_000, clean[2] + 5_000]
    assert stage.defects() == set()
    assert bodies(unit) == bodies(CLEAN_UNIT)


def test_a_delay_past_the_timeout_loses_the_answer_but_not_the_batch() -> None:
    stage, unit = play(lambda s: [Delay(OnCalls(3), s.clock, by_ms=60_000)])
    assert arrived(stage) == [[1, 2], [3, 4], [5, 6]]
    assert unit.device.log.acknowledged_through == 4


@pytest.mark.parametrize(("by_ms", "acknowledged"), [(29_999, 6), (30_000, 4)])
def test_the_sender_stops_waiting_exactly_at_the_timeout(by_ms: int, acknowledged: int) -> None:
    _, unit = play(lambda s: [Delay(OnCalls(3), s.clock, by_ms=by_ms, timeout_ms=30_000)])
    assert unit.device.log.acknowledged_through == acknowledged


def test_a_lost_request_looks_like_a_lost_answer_to_the_sender_only() -> None:
    stage, unit = play(lambda s: [DropRequest(OnCalls(3))])
    assert arrived(stage) == [[1, 2], [3, 4]]
    assert unit.device.log.acknowledged_through == 4
    assert stage.sync(unit)


def test_offline_ends_on_time() -> None:
    stage, unit = play(lambda s: [Offline(s.clock, 0, s.clock.now_ms() + 1)])
    window: Offline = Offline(stage.clock, 0, stage.clock.now_ms() + HOUR_MS)
    assert not stage.sync(unit, window)
    stage.clock.advance(HOUR_MS)
    assert stage.sync(unit, window)
    assert arrived(stage) == [[1, 2, 3, 4, 5, 6]]


def test_skipping_leaves_one_hole_and_a_sound_chain() -> None:
    stage, unit = play(before_third=lambda u: SkipSequence().apply(u.device))
    assert [event.sequence for event in unit.device.log.events] == [1, 2, 4, 5, 6, 7]
    assert stage.defects() == {Defect.GAP}


def test_skipping_three_numbers_survives_a_reboot() -> None:
    stage, unit = play()
    SkipSequence(3).apply(unit.device)
    unit.device.reboot()
    beats(stage, unit, 2)
    assert [event.sequence for event in unit.device.log.events][-3:] == [6, 10, 11]


def test_a_lost_event_leaves_a_hole_and_a_link_to_nothing() -> None:
    stage, unit = play()
    beats(stage, unit, 3)
    LoseStoredEvent(sequence=8).apply(unit.device)
    stage.sync(unit)
    assert stage.defects() == {Defect.GAP, Defect.BROKEN_CHAIN}


@pytest.mark.parametrize("fault", [TamperStoredEvent(99), LoseStoredEvent(99)])
def test_a_fault_without_a_target_is_refused(fault) -> None:
    with pytest.raises(LookupError):
        fault.apply(play()[1].device)


def test_a_fault_that_never_strikes_is_reported() -> None:
    stage = Stage("idle")
    locker = stage.locker("locker")
    stage.break_device(locker, LosePower(PowerCut.MID_WRITE, stage.fault_entropy("x"), 99))
    stage.break_device(locker, KeepTalkingWhenRevoked())
    stage.break_locker(locker, JamLock(locker.door(1)))
    stage.break_locker(locker, FailDoorSensor(locker.door(2)))
    stage.break_device(locker, SkipSequence())
    stage.sync(locker, DropAnswer(OnCalls(9)), Offline(stage.clock, 0, 1), ReplayOldest(Always()))
    assert [problem.split()[0] for problem in stage.mismatches()] == [
        "LosePower",
        "KeepTalkingWhenRevoked",
        "JamLock",
        "FailDoorSensor",
        "SkipSequence",
        "DropAnswer",
        "Offline",
        "ReplayOldest",
    ]


@pytest.mark.parametrize(
    ("shift", "defect"),
    [(2 * HOUR_MS, Defect.CLOCK_AHEAD), (-2 * HOUR_MS, Defect.CLOCK_WENT_BACK)],
)
def test_shifting_the_clock_changes_times_only(shift: int, defect: Defect) -> None:
    stage, unit = play(before_third=lambda u: ShiftClock(shift).apply(u.device))
    assert stage.defects() == {defect}
    moved = [
        event.occurred_at_ms - clean.occurred_at_ms
        for event, clean in zip(unit.device.log.events, CLEAN_UNIT.device.log.events, strict=True)
    ]
    assert moved == [0, 0, shift, shift, shift, shift]


def test_tampering_breaks_one_signature_and_the_link_after_it() -> None:
    stage, unit = play()
    beats(stage, unit, 3)
    TamperStoredEvent(sequence=8).apply(unit.device)
    stage.sync(unit)
    assert stage.defects() == {Defect.BAD_SIGNATURE, Defect.BROKEN_CHAIN}
    bad = [
        event for event in unit.device.log.events if not event.is_signed_by(unit.device.public_key)
    ]
    assert [event.sequence for event in bad] == [8]


def test_tampering_survives_a_reboot() -> None:
    _, unit = play()
    TamperStoredEvent(sequence=3).apply(unit.device)
    before = bodies(unit)
    unit.device.reboot()
    assert bodies(unit) == before != bodies(CLEAN_UNIT)


def test_a_clone_forks_the_log_and_leaves_the_original_alone() -> None:
    stage, unit = play()
    clone = clone_device(unit.device, stage.fault_entropy("clone"))
    assert clone.log.events == unit.device.log.events
    assert clone.public_key.hex == unit.device.public_key.hex
    mine: DeviceEvent = unit.device.record("HEARTBEAT", BEAT)
    theirs: DeviceEvent = clone.record("HEARTBEAT", BEAT)
    assert mine.sequence == theirs.sequence == 7
    assert mine.prev_hash == theirs.prev_hash
    assert mine.hash != theirs.hash
    assert theirs.is_signed_by(unit.device.public_key)
    stage.sync(unit)
    stage.sync_device(clone)
    assert stage.defects() == {Defect.FORKED}


def test_a_clone_that_is_behind_notices_and_stops() -> None:
    stage, unit = play()
    clone = clone_device(unit.device, stage.fault_entropy("clone"))
    beats(stage, unit, 3)
    stage.sync(unit)
    clone.record("HEARTBEAT", BEAT)
    stage.sync_device(clone)
    assert clone.stopped


@pytest.mark.parametrize("batch_size", [1, 2, 50])
@pytest.mark.parametrize("lost", [(), (1,), (1, 2), (1, 2, 3)], ids=str)
def test_a_device_restored_from_an_old_copy_stops_and_keeps_every_event(
    batch_size: int, lost: tuple[int, ...]
) -> None:
    stage = Stage("restored")
    unit = stage.phone("phone")
    beats(stage, unit, 3)
    stage.sync(unit)
    old_copy = unit.device.flash.content
    beats(stage, unit, 3)
    stage.sync(unit)
    RestoreStorage(old_copy).apply(unit.device)
    beats(stage, unit, 4)
    stage.sync(unit, DropAnswer(OnCalls(*lost)), batch_size=batch_size)
    assert [event.sequence for event in unit.device.log.unacknowledged()] == [4, 5, 6, 7]
    stage.sync(unit, batch_size=batch_size)
    assert unit.device.stop_reason == "SERVER_HOLDS_ANOTHER_EVENT"
    assert [event.sequence for event in unit.device.log.unacknowledged()] == [4, 5, 6, 7]


def test_a_revoked_device_stops_unless_told_to_keep_talking() -> None:
    honest_stage, honest = play()
    honest_stage.set_status(honest, "REVOKED")
    beats(honest_stage, honest, 1)
    honest_stage.sync(honest)
    assert honest.device.stopped
    with pytest.raises(WrongReporterError):
        honest.device.record("HEARTBEAT", BEAT)

    stage, unit = play()
    KeepTalkingWhenRevoked().apply(unit.device)
    stage.set_status(unit, "REVOKED")
    beats(stage, unit, 1)
    stage.sync(unit)
    beats(stage, unit, 1)
    stage.sync(unit)
    assert arrived(stage)[-2:] == [[7], [8]]
    assert stage.defects() == set()


@pytest.mark.parametrize("seed", range(12))
def test_stacked_random_faults_never_lose_or_repeat_an_event(seed: int) -> None:
    def run() -> tuple[Stage, Unit]:
        stage = Stage(f"storm-{seed}")
        unit = stage.phone("phone")
        dice = stage.fault_entropy
        faults: list[LinkFault] = [
            DropAnswer(Chance(30, dice("drop"))),
            Duplicate(Chance(30, dice("duplicate"))),
            Reorder(Chance(30, dice("reorder"))),
            Delay(Chance(30, dice("delay")), stage.clock, by_ms=45_000),
        ]
        for _ in range(6):
            beats(stage, unit, 5)
            stage.sync(unit, *faults, batch_size=2)
        stage.sync(unit)
        return stage, unit

    stage, unit = run()
    assert unit.device.log.acknowledged_through == 30
    first = [a.event.sequence for a in stage.server.arrivals if a.verdict.outcome == "APPLY"]
    assert len(first) == len(set(first))
    assert all(
        stage.server.final_verdict(event).outcome == "APPLY" for event in unit.device.log.events
    )
    assert stage.defects() <= {Defect.REDELIVERED, Defect.OUT_OF_ORDER}
    assert stage.lines() == run()[0].lines()


def test_triggers_count_and_repeat() -> None:
    calls = OnCalls(2, 3)
    assert [calls.fires() for _ in range(4)] == [False, True, True, False]
    assert Always().fires()
    draws = [
        [Chance(50, Stage("dice").fault_entropy("x")).fires() for _ in range(1)] for _ in range(2)
    ]
    assert draws[0] == draws[1]


def test_the_last_hash_matches_after_a_restore_and_only_the_conflict_shows_the_loss() -> None:
    stage = Stage("reviewed")
    unit = stage.phone("phone")
    beats(stage, unit, 3)
    stage.sync(unit)
    old_copy = unit.device.flash.content
    beats(stage, unit, 3)
    stage.sync(unit)
    RestoreStorage(old_copy).apply(unit.device)
    beats(stage, unit, 4)
    ack = stage.deliver(unit, *unit.device.log.unacknowledged())
    last = unit.device.log.events[-1]
    assert ack.acknowledged_through == last.sequence == 7
    assert stage.server.held_hash(unit.device.device_id, 7) == last.hash
    assert ack.conflict_at == 4


def test_an_answer_never_acknowledges_an_event_that_was_not_in_its_batch() -> None:
    stage = Stage("ahead")
    unit = stage.phone("phone")
    beats(stage, unit, 2)
    old_copy = unit.device.flash.content
    beats(stage, unit, 1)
    stage.sync(unit)
    RestoreStorage(old_copy).apply(unit.device)
    beats(stage, unit, 1)
    stage.sync(unit, DropRequest(OnCalls(2)), batch_size=2)
    assert [event.sequence for event in unit.device.log.unacknowledged()] == [3]
    stage.sync(unit)
    assert unit.device.stop_reason == "SERVER_HOLDS_ANOTHER_EVENT"
