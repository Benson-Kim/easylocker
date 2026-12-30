import re
from dataclasses import fields, replace
from datetime import datetime, timedelta, timezone
from itertools import product
from pathlib import Path
from uuid import UUID

import pytest

from app.features.unlock_commands.domain import unlock_command
from app.features.unlock_commands.domain.errors import (
    AnswerMismatchError,
    CommandUnresolvedError,
    IdempotencyKeyReusedError,
    InvalidUnlockCommandError,
    NotSentError,
)
from app.features.unlock_commands.domain.events import (
    DoorStateQueryDue,
    MaintenanceCaseRequired,
    RateCapReached,
    UnexpectedDoorOpening,
    UnlockSettled,
)
from app.features.unlock_commands.domain.opening import OpeningRefused, request_open
from app.features.unlock_commands.domain.rate_cap import PastCommand, RateCap, decide_open
from app.features.unlock_commands.domain.unlock_command import (
    DeviceReport,
    Disposition,
    DoorHistory,
    UnlockCommand,
    UnlockOrder,
    UnlockReason,
    UnlockStatus,
)

S = UnlockStatus
R = DeviceReport
NOW = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
LIFETIME = timedelta(seconds=30)
EXPIRY = NOW + LIFETIME
WAIT = timedelta(seconds=10)
SKEW = timedelta(seconds=5)
CAP = RateCap(3, timedelta(seconds=60))
NONCE = b"n" * 16
DEVICE = UUID(int=5)
ORDER = UnlockOrder(DEVICE, UUID(int=6), UnlockReason.PAID_RELEASE, "key-1")
AWAITING = {S.SENT, S.ACKED}

REPORT_MOVES = {
    (S.SENT, R.ACKNOWLEDGED): S.ACKED,
    (S.SENT, R.DOOR_OPENED): S.DOOR_OPENED,
    (S.ACKED, R.DOOR_OPENED): S.DOOR_OPENED,
    (S.SENT, R.LOCK_DID_NOT_MOVE): S.FAILED,
    (S.ACKED, R.LOCK_DID_NOT_MOVE): S.FAILED,
    (S.DOOR_OPENED, R.DOOR_CLOSED): S.DOOR_CLOSED,
}
HISTORY_MOVES = {
    DoorHistory.OPENED: S.DOOR_OPENED,
    DoorHistory.OPENED_AND_CLOSED: S.DOOR_CLOSED,
    DoorHistory.LOCK_DID_NOT_MOVE: S.FAILED,
    DoorHistory.NEVER_ACTED: S.TIMED_OUT,
}


def open_door(order=ORDER, number=1, nonce=NONCE, lifetime=LIFETIME, earlier=(), recent=()):
    return request_open(
        UUID(int=number), order, nonce, lifetime, NOW, earlier=earlier, recent=recent, cap=CAP
    )


def requested() -> UnlockCommand:
    return open_door().command


def command_in(status) -> UnlockCommand:
    command = requested()
    if status is S.REQUESTED:
        return command
    if status is S.TIMED_OUT:
        command.mark_sent(EXPIRY)
        return command
    command.mark_sent(NOW)
    reports = {
        S.ACKED: [R.ACKNOWLEDGED],
        S.DOOR_OPENED: [R.ACKNOWLEDGED, R.DOOR_OPENED],
        S.DOOR_CLOSED: [R.ACKNOWLEDGED, R.DOOR_OPENED, R.DOOR_CLOSED],
        S.FAILED: [R.LOCK_DID_NOT_MOVE],
    }
    for report in reports.get(status, []):
        command.record_report(report, NONCE, NOW)
    if status is S.OUTCOME_UNKNOWN:
        command.stop_waiting(NOW + WAIT, WAIT)
    assert command.status is status
    return command


@pytest.mark.parametrize(("status", "report"), list(product(S, R)))
def test_every_report_in_every_state(status, report) -> None:
    command = command_in(status)
    if status is S.REQUESTED:
        with pytest.raises(NotSentError):
            command.record_report(report, NONCE, NOW)
        return
    outcome = command.record_report(report, NONCE, NOW)
    assert command.status is REPORT_MOVES.get((status, report), status)
    if status is S.OUTCOME_UNKNOWN:
        assert outcome.events == (DoorStateQueryDue(command.id),)
    elif status in {S.FAILED, S.TIMED_OUT} and report is R.DOOR_OPENED:
        assert outcome.events == (UnexpectedDoorOpening(command.id),)


@pytest.mark.parametrize(("status", "history"), list(product(S, DoorHistory)))
def test_a_door_query_resolves_only_an_unknown_outcome(status, history) -> None:
    command = command_in(status)
    if status is S.REQUESTED:
        with pytest.raises(NotSentError):
            command.apply_door_history(history, NONCE, EXPIRY + SKEW, EXPIRY + SKEW, SKEW)
        return
    command.apply_door_history(history, NONCE, EXPIRY + SKEW, EXPIRY + SKEW, SKEW)
    resolves = status is S.OUTCOME_UNKNOWN
    assert command.status is (HISTORY_MOVES.get(history, status) if resolves else status)


@pytest.mark.parametrize("status", S)
def test_stop_waiting(status) -> None:
    command = command_in(status)
    outcome = command.stop_waiting(NOW + WAIT, WAIT)
    lost = status in AWAITING
    assert command.status is (S.OUTCOME_UNKNOWN if lost else status)
    assert outcome.events == ((DoorStateQueryDue(command.id),) if lost else ())


@pytest.mark.parametrize("status", S)
def test_mark_sent(status) -> None:
    command = command_in(status)
    command.mark_sent(NOW)
    assert command.status is (S.SENT if status is S.REQUESTED else status)


def test_waiting_ends_exactly_on_time() -> None:
    command = command_in(S.SENT)
    early = command.stop_waiting(NOW + WAIT - timedelta(microseconds=1), WAIT)
    assert early.disposition is Disposition.UNCHANGED
    assert command.status is S.SENT


def test_an_expired_command_is_never_sent() -> None:
    command = requested()
    outcome = command.mark_sent(EXPIRY)
    assert command.status is S.TIMED_OUT
    assert command.sent_at is None
    assert outcome.events == (UnlockSettled(command.id, "timed_out"),)


@pytest.mark.parametrize("report", R)
def test_a_repeated_report_changes_nothing(report) -> None:
    start = {R.DOOR_CLOSED: S.DOOR_OPENED}.get(report, S.SENT)
    command = command_in(start)
    assert command.record_report(report, NONCE, NOW).disposition is Disposition.MOVED
    settled = (command.status, command.settled_at)
    again = command.record_report(report, NONCE, NOW + timedelta(seconds=1))
    assert (again.disposition, again.events) == (Disposition.UNCHANGED, ())
    assert (command.status, command.settled_at) == settled


def test_a_late_acknowledgement_does_not_undo_an_open_door() -> None:
    command = command_in(S.SENT)
    command.record_report(R.DOOR_OPENED, NONCE, NOW)
    command.record_report(R.ACKNOWLEDGED, NONCE, NOW)
    assert command.status is S.DOOR_OPENED


@pytest.mark.parametrize("status", sorted(AWAITING))
@pytest.mark.parametrize("report", [R.ACKNOWLEDGED, R.DOOR_OPENED, R.LOCK_DID_NOT_MOVE])
def test_an_answer_after_expiry_is_checked_with_the_door(status, report) -> None:
    command = command_in(status)
    if (status, report) == (S.ACKED, R.ACKNOWLEDGED):
        command.record_report(report, NONCE, EXPIRY)
        assert command.status is S.ACKED
        return
    outcome = command.record_report(report, NONCE, EXPIRY)
    assert command.status is S.OUTCOME_UNKNOWN
    assert outcome.events == (DoorStateQueryDue(command.id),)


def test_a_door_may_close_long_after_the_command_expired() -> None:
    command = command_in(S.DOOR_OPENED)
    command.record_report(R.DOOR_CLOSED, NONCE, EXPIRY + timedelta(minutes=5))
    assert command.status is S.DOOR_CLOSED


def test_never_acted_is_final_only_once_the_device_must_refuse_the_command() -> None:
    command = command_in(S.OUTCOME_UNKNOWN)
    too_soon = EXPIRY + SKEW - timedelta(microseconds=1)
    command.apply_door_history(DoorHistory.NEVER_ACTED, NONCE, too_soon, EXPIRY + LIFETIME, SKEW)
    assert command.status is S.OUTCOME_UNKNOWN
    command.apply_door_history(DoorHistory.NEVER_ACTED, NONCE, EXPIRY + SKEW, EXPIRY + SKEW, SKEW)
    assert command.status is S.TIMED_OUT


def test_an_answer_with_another_nonce_is_refused_without_showing_it() -> None:
    command = command_in(S.SENT)
    with pytest.raises(AnswerMismatchError) as caught:
        command.record_report(R.DOOR_OPENED, b"x" * 16, NOW)
    assert command.status is S.SENT
    assert "nnnn" not in repr(caught.value) + repr(command)


@pytest.mark.parametrize(
    ("nonce", "lifetime"),
    [(b"short", LIFETIME), (NONCE, timedelta(0)), (NONCE, -LIFETIME)],
)
def test_a_command_needs_a_real_nonce_and_a_lifetime(nonce, lifetime) -> None:
    with pytest.raises(InvalidUnlockCommandError):
        open_door(nonce=nonce, lifetime=lifetime)


def test_a_command_opens_exactly_one_compartment() -> None:
    with pytest.raises(InvalidUnlockCommandError):
        UnlockOrder(DEVICE, [UUID(int=6), UUID(int=7)], UnlockReason.SERVICE, "key-1")
    assert [f.name for f in fields(UnlockOrder) if "compartment" in f.name] == ["compartment_id"]


def test_nothing_in_the_feature_names_a_bulk_open() -> None:
    feature = Path(unlock_command.__file__).parents[1]
    sources = [path.read_text() for path in feature.rglob("*.py")]
    assert sources
    bulk = re.compile(r"bulk|open_all|unlock_all|compartment_ids|compartments", re.IGNORECASE)
    assert not any(bulk.search(source) for source in sources)


def past(*seconds_ago: float, device=DEVICE) -> list[PastCommand]:
    return [PastCommand(device, NOW - timedelta(seconds=s)) for s in seconds_ago]


@pytest.mark.parametrize(
    ("history", "allowed"),
    [
        ([], True),
        (past(1, 2), True),
        (past(1, 2, 3), False),
        (past(1, 2, 59.9), False),
        (past(1, 2, 60), True),
        (past(1, 2, -5), False),
        (past(1, 2) + past(3, 4, 5, device=UUID(int=8)), True),
    ],
)
def test_the_rate_cap_counts_one_device_in_a_sliding_window(history, allowed) -> None:
    decision = decide_open(DEVICE, history, CAP, NOW)
    assert decision.allowed is allowed


def test_retry_is_offered_when_a_place_really_frees_up() -> None:
    history = past(5, 40, 30, 20)
    decision = decide_open(DEVICE, history, CAP, NOW)
    assert decision.retry_at == NOW + timedelta(seconds=30)
    assert decide_open(DEVICE, history, CAP, decision.retry_at).allowed


def test_mass_opening_stops_at_the_cap() -> None:
    history: list[PastCommand] = []
    opened = 0
    for step in range(50):
        now = NOW + timedelta(seconds=step)
        if decide_open(DEVICE, history, CAP, now).allowed:
            history.append(PastCommand(DEVICE, now))
            opened += 1
    assert opened == 3


@pytest.mark.parametrize("bad", [0, -1, True, 1.5])
def test_a_cap_without_a_limit_is_refused(bad) -> None:
    with pytest.raises(InvalidUnlockCommandError):
        RateCap(bad, timedelta(seconds=60))


@pytest.mark.parametrize("answer_first", [True, False])
def test_a_door_that_closed_while_the_outcome_was_unknown_ends_closed(answer_first) -> None:
    command = command_in(S.OUTCOME_UNKNOWN)
    if not answer_first:
        command.record_report(R.DOOR_OPENED, NONCE, EXPIRY)
        command.record_report(R.DOOR_CLOSED, NONCE, EXPIRY)
    command.apply_door_history(DoorHistory.OPENED, NONCE, EXPIRY, EXPIRY, SKEW)
    if answer_first:
        assert command.status is S.DOOR_OPENED
        command.record_report(R.DOOR_CLOSED, NONCE, EXPIRY)
    assert command.status is S.DOOR_CLOSED


def test_an_answer_cannot_come_before_its_question() -> None:
    command = command_in(S.OUTCOME_UNKNOWN)
    with pytest.raises(InvalidUnlockCommandError):
        command.apply_door_history(DoorHistory.OPENED, NONCE, EXPIRY, NOW, SKEW)


def test_an_outcome_nobody_can_learn_gets_one_owner() -> None:
    command = command_in(S.OUTCOME_UNKNOWN)
    hour = timedelta(hours=1)
    due = NOW + WAIT + hour
    assert command.check_unknown_deadline(due - timedelta(microseconds=1), hour).events == ()
    assert command.check_unknown_deadline(due, hour).events == (
        MaintenanceCaseRequired(command.id),
    )
    assert command.check_unknown_deadline(due, hour).events == ()
    assert command.status is S.OUTCOME_UNKNOWN


@pytest.mark.parametrize("status", S)
def test_no_second_command_for_a_door_while_one_is_unresolved(status) -> None:
    first = command_in(status)
    again = replace(ORDER, idempotency_key="key-2")
    if status in {S.REQUESTED, S.SENT, S.ACKED, S.OUTCOME_UNKNOWN}:
        with pytest.raises(CommandUnresolvedError):
            open_door(again, number=2, earlier=[first])
    else:
        assert open_door(again, number=2, earlier=[first]).is_new
    elsewhere = replace(again, compartment_id=UUID(int=7))
    assert open_door(elsewhere, number=2, earlier=[first]).is_new


def test_a_repeated_key_returns_the_first_command_even_at_the_cap() -> None:
    first = command_in(S.SENT)
    repeated = open_door(number=2, earlier=[first], recent=past(1, 2, 3))
    assert repeated.command is first
    assert not repeated.is_new


def test_one_key_cannot_open_two_doors() -> None:
    other_door = replace(ORDER, compartment_id=UUID(int=7))
    with pytest.raises(IdempotencyKeyReusedError):
        open_door(other_door, number=2, earlier=[command_in(S.DOOR_CLOSED)])


def test_reaching_the_cap_creates_no_command_and_raises_an_alarm() -> None:
    refused = open_door(recent=past(1, 2, 3))
    assert refused == OpeningRefused(NOW + timedelta(seconds=57), (RateCapReached(DEVICE),))
