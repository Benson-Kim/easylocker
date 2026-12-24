from device_sim.clock import DAY_MS, HOUR_MS, MINUTE_MS
from device_sim.errors import PowerLostError
from device_sim.faults import (
    Delay,
    DropAnswer,
    DropRequest,
    Duplicate,
    KeepTalkingWhenRevoked,
    LosePower,
    LoseStoredEvent,
    Offline,
    OnCalls,
    Reorder,
    RestoreStorage,
    ShiftClock,
    SkipSequence,
    TamperStoredEvent,
    clone_device,
)
from device_sim.journal import PowerCut
from device_sim.payloads import HolderRef
from device_sim.requests import SyncRequest
from device_sim.scenarios.base import Scenario
from device_sim.scenarios.worked_examples import PHONE_HEARTBEAT
from device_sim.stage import (
    APPLIED,
    RESENT,
    UNCONFIRMED,
    WAITS_FOR_NUMBER,
    Stage,
    Unit,
    applied,
    conflict,
    quarantined,
)
from device_sim.wire import BatchAck, DeviceEvent


def _hand_ins(stage: Stage, phone: Unit, shop: HolderRef, count: int) -> list[DeviceEvent]:
    """One hand-in every ten minutes, each of its own parcel."""
    events = []
    for _ in range(count):
        parcel = stage.parcel("IN_TRANSIT", phone.holder, destination=shop)
        stage.clock.advance(10 * MINUTE_MS)
        events.append(stage.move(phone, parcel, phone.holder, shop))
    return events


def phone_offline_all_day(stage: Stage) -> None:
    phone, desk = stage.phone("rider"), stage.location()
    parcel = stage.parcel("READY")
    collect = stage.issue([phone], parcel, "COLLECT", parcel.seller, phone.holder)
    other = stage.parcel("IN_TRANSIT", phone.holder)
    offline: Offline[SyncRequest, BatchAck] = Offline(
        stage.clock, stage.clock.now_ms(), stage.clock.now_ms() + DAY_MS // 2
    )
    stage.at(9)
    collected = phone.device.use_code(collect.record.grant_id, collect.entry).event
    stage.sync(phone, offline)
    stage.at(11)
    left_at_desk = stage.move(phone, other, phone.holder, desk)
    stage.at(15)
    handed_in = stage.move(phone, parcel, phone.holder, desk)
    stage.sync(phone, offline)
    stage.at(19, 30)
    stage.sync(phone, offline)
    stage.expect(collected, APPLIED)
    stage.expect(left_at_desk, UNCONFIRMED)
    stage.expect(handed_in, UNCONFIRMED)
    stage.expect_parcel(parcel, "AT_HUB", desk)


def lost_acknowledgement(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    first, second = _hand_ins(stage, phone, shop, 2)
    stage.sync(phone, DropAnswer(OnCalls(1)))
    (third,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(first, UNCONFIRMED, RESENT)
    stage.expect(second, UNCONFIRMED, RESENT)
    stage.expect(third, UNCONFIRMED)


def slow_network(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (event,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone, Delay(OnCalls(1), stage.clock, by_ms=5 * MINUTE_MS))
    stage.sync(phone)
    stage.expect(event, UNCONFIRMED, RESENT)


def duplicated_batch(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    events = _hand_ins(stage, phone, shop, 3)
    stage.sync(phone, Duplicate(OnCalls(1)))
    for event in events:
        stage.expect(event, UNCONFIRMED, RESENT)


def reordered_batches(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    first, second, third, fourth = _hand_ins(stage, phone, shop, 4)
    stage.sync(phone, Reorder(OnCalls(1)), batch_size=2)
    stage.expect(first, UNCONFIRMED)
    stage.expect(second, UNCONFIRMED)
    stage.expect(third, WAITS_FOR_NUMBER, final=UNCONFIRMED)
    stage.expect(fourth, WAITS_FOR_NUMBER, final=UNCONFIRMED)


def skipped_number(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (before,) = _hand_ins(stage, phone, shop, 1)
    stage.break_device(phone, SkipSequence())
    after = _hand_ins(stage, phone, shop, 2)
    stage.sync(phone)
    stage.expect(before, UNCONFIRMED)
    for event in after:
        stage.expect(event, WAITS_FOR_NUMBER)


def request_lost(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (event,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone, DropRequest(OnCalls(1)))
    stage.clock.advance(MINUTE_MS)
    stage.sync(phone)
    stage.expect(event, UNCONFIRMED)


def lost_event_and_closed_gap(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    first, second, lost, fourth, fifth = _hand_ins(stage, phone, shop, 5)
    stage.break_device(phone, LoseStoredEvent(sequence=3))
    stage.sync(phone)
    stage.clock.advance(DAY_MS)
    stage.close_gap(phone, "the phone's storage lost this event")
    stage.clock.advance(HOUR_MS)
    stage.deliver(phone, lost)
    stage.expect(first, UNCONFIRMED)
    stage.expect(second, UNCONFIRMED)
    stage.expect(fourth, WAITS_FOR_NUMBER, final=applied("AFTER_GAP", "UNCONFIRMED"))
    stage.expect(fifth, WAITS_FOR_NUMBER, final=UNCONFIRMED)
    stage.expect(lost, quarantined("GAP_CLOSED"))


def restored_phone(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    shared = _hand_ins(stage, phone, shop, 3)
    stage.sync(phone)
    old_copy = phone.device.flash.content
    forgotten = _hand_ins(stage, phone, shop, 3)
    stage.sync(phone)
    stage.break_device(phone, RestoreStorage(old_copy))
    again = _hand_ins(stage, phone, shop, 4)
    stage.sync(phone)
    for event in (*shared, *forgotten):
        stage.expect(event, UNCONFIRMED)
    stage.expect(again[0], quarantined("SEQUENCE_REUSED", "FLAG_DEVICE"))
    for event in again[1:]:
        stage.expect(event, quarantined("BROKEN_CHAIN", "FLAG_DEVICE"))


def foreign_event(stage: Stage) -> None:
    phone, other, shop = stage.phone("rider"), stage.phone("other-rider"), stage.location()
    before, after = _hand_ins(stage, phone, shop, 2)
    (foreign,) = _hand_ins(stage, other, shop, 1)
    stage.deliver(phone, before, after, foreign)
    (later,) = _hand_ins(stage, phone, shop, 1)
    stage.expect(before, UNCONFIRMED)
    stage.expect(after, UNCONFIRMED)
    stage.expect(foreign, quarantined("BAD_SIGNATURE", "FLAG_DEVICE"))
    stage.deliver(phone, later)
    stage.expect(later, UNCONFIRMED)


def event_without_canonical_form(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (before,) = _hand_ins(stage, phone, shop, 1)
    poison = phone.device.record_unchecked(
        "HEARTBEAT", {**PHONE_HEARTBEAT.to_wire(), "battery_pct": 80.5}
    )
    (after,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(before, UNCONFIRMED)
    stage.expect(poison, quarantined("MALFORMED"))
    stage.expect(after, UNCONFIRMED)


def clock_ahead(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    stage.break_device(phone, ShiftClock(2 * HOUR_MS))
    (ahead,) = _hand_ins(stage, phone, shop, 1)
    phone.device.clock.correct()
    (corrected,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(ahead, conflict("BAD_TIME"))
    stage.expect(corrected, UNCONFIRMED)


def clock_ahead_heartbeat(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    stage.break_device(phone, ShiftClock(30 * DAY_MS))
    stage.expect(phone.device.record("HEARTBEAT", PHONE_HEARTBEAT), APPLIED)
    phone.device.clock.correct()
    (corrected,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(corrected, UNCONFIRMED)


def clock_set_back(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (before,) = _hand_ins(stage, phone, shop, 1)
    stage.break_device(phone, ShiftClock(-3 * HOUR_MS))
    (after,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(before, UNCONFIRMED)
    stage.expect(after, applied("CLOCK_SUSPECT", "UNCONFIRMED"))


def cloned_phone(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (shared,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    clone = clone_device(phone.device, stage.fault_entropy("clone"))
    honest = _hand_ins(stage, phone, shop, 2)
    stage.sync(phone)
    forged = []
    for _ in range(2):
        stage.clock.advance(MINUTE_MS)
        forged.append(clone.record("HEARTBEAT", PHONE_HEARTBEAT))
    stage.sync_device(clone)
    stage.expect(shared, UNCONFIRMED)
    for event in honest:
        stage.expect(event, UNCONFIRMED)
    stage.expect(forged[0], quarantined("SEQUENCE_REUSED", "FLAG_DEVICE"))
    stage.expect(forged[1], quarantined("BROKEN_CHAIN", "FLAG_DEVICE"))


def tampered_log(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    before, _, after, last = _hand_ins(stage, phone, shop, 4)
    stage.break_device(phone, TamperStoredEvent(sequence=2))
    stage.sync(phone)
    stage.expect(before, UNCONFIRMED)
    stage.expect(phone.device.log.events[1], quarantined("BAD_SIGNATURE", "FLAG_DEVICE"))
    stage.expect(after, quarantined("BROKEN_CHAIN", "FLAG_DEVICE"))
    stage.expect(last, UNCONFIRMED)


def malformed_event(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (before,) = _hand_ins(stage, phone, shop, 1)
    poison = phone.device.record_unchecked("TRANSFER", {"parcel": "wrong shape"})
    (after,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(before, UNCONFIRMED)
    stage.expect(poison, quarantined("MALFORMED"))
    stage.expect(after, UNCONFIRMED)


def reboot_mid_write(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    (before,) = _hand_ins(stage, phone, shop, 1)
    survivors = [before]
    for point in PowerCut:
        parcel = stage.parcel("IN_TRANSIT", phone.holder, destination=shop)
        stage.break_device(phone, LosePower(point, stage.fault_entropy(point.value)))
        try:
            stage.move(phone, parcel, phone.holder, shop)
        except PowerLostError:
            stage.clock.advance(MINUTE_MS)
            phone.device.reboot()
        survivors = list(phone.device.log.events)
    survivors += _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    for event in survivors:
        stage.expect(event, UNCONFIRMED)


def revoked_phone_keeps_talking(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    stage.break_device(phone, KeepTalkingWhenRevoked())
    (before,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.set_status(phone, "REVOKED")
    stage.expect(before, UNCONFIRMED)
    for _ in range(2):
        (event,) = _hand_ins(stage, phone, shop, 1)
        stage.sync(phone)
        stage.expect(event, conflict("REVOKED_DEVICE"))


def suspended_phone(stage: Stage) -> None:
    phone, shop = stage.phone("rider"), stage.location()
    stage.set_status(phone, "SUSPENDED")
    (event,) = _hand_ins(stage, phone, shop, 1)
    stage.sync(phone)
    stage.expect(event, conflict("DEVICE_NOT_ACTIVE"))


def revoked_code_used_offline(stage: Stage) -> None:
    desk = stage.desk("shop")
    parcel = stage.parcel("AT_POINT", desk.holder, destination=desk.holder)
    code = stage.issue([desk], parcel, "HANDOVER", desk.holder, parcel.recipient)
    stage.at(9)
    stage.revoke_grant(code)
    stage.at(10)
    event = desk.device.use_code(code.record.grant_id, code.entry).event
    stage.at(16)
    stage.sync(desk)
    stage.expect(event, applied("KNOWN_RISK"))
    stage.expect_parcel(parcel, "DELIVERED", parcel.recipient)


SYNC_SCENARIOS = (
    Scenario(
        "phone-offline-all-day",
        "A rider collects, drops and hands in with no network, then syncs in the evening",
        phone_offline_all_day,
        ("C17",),
    ),
    Scenario("ack-lost", "The server stores a batch and its answer is lost", lost_acknowledgement),
    Scenario("slow-network", "A batch arrives after the device stopped waiting", slow_network),
    Scenario("batch-duplicated", "The network delivers one batch twice", duplicated_batch),
    Scenario("batches-reordered", "The second batch overtakes the first", reordered_batches),
    Scenario("request-lost", "A batch is lost and the phone cannot tell", request_lost),
    Scenario(
        "event-lost-gap-closed",
        "A stored event is gone; support closes the gap; then the event turns up",
        lost_event_and_closed_gap,
    ),
    Scenario("phone-restored", "A phone is restored from an old copy and goes on", restored_phone),
    Scenario("foreign-event", "A batch holds another phone's event", foreign_event, ("C33",)),
    Scenario(
        "no-canonical-form",
        "One event carries a fraction, so its signed bytes cannot be rebuilt",
        event_without_canonical_form,
        ("C33",),
    ),
    Scenario("sequence-gap", "A number is missing and never comes", skipped_number),
    Scenario("clock-ahead", "A phone's clock runs two hours ahead", clock_ahead, ("C22",)),
    Scenario(
        "clock-ahead-heartbeat",
        "A heartbeat dated a month ahead must not spoil the hand-offs after it",
        clock_ahead_heartbeat,
        ("C22",),
    ),
    Scenario("clock-set-back", "A phone's clock is set back", clock_set_back, ("C22",)),
    Scenario("phone-cloned", "Two phones share one key and one history", cloned_phone),
    Scenario("log-tampered", "A stored event is changed after signing", tampered_log),
    Scenario("malformed-event", "One event has the wrong shape", malformed_event, ("C33",)),
    Scenario("reboot-mid-write", "Power fails around three different writes", reboot_mid_write),
    Scenario(
        "revoked-keeps-talking",
        "A revoked phone ignores being told",
        revoked_phone_keeps_talking,
        ("C31",),
    ),
    Scenario("device-suspended", "A suspended phone sends an event", suspended_phone),
    Scenario(
        "revoked-code-offline",
        "A code is revoked on the server and used at a shop that has not heard",
        revoked_code_used_offline,
        ("C32",),
    ),
)
