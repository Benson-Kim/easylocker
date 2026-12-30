"""The time to collect stands still while the recipient waits for somebody's answer."""

from dataclasses import replace
from datetime import timedelta

import pytest

from app.features.parcels.domain import errors
from app.features.parcels.domain.facts import (
    CustodyFacts,
    ExpiryCheck,
    PaymentFacts,
    Resumption,
)
from app.features.parcels.domain.parcel import Parcel

HOUR = timedelta(hours=1)
AT_ONCE = ExpiryCheck(timedelta(0), timedelta(0))


def kinds(parcel):
    return [type(event).__name__ for event in parcel.pull_events()]


@pytest.fixture
def waiting(world):
    return Parcel(world.record("AT_POINT", pickup_deadline=world.now + HOUR))


def test_a_paused_parcel_does_not_expire_and_gets_its_time_back(world, waiting):
    waiting.pause_deadline(world.now)
    late = world.now + 30 * HOUR
    with pytest.raises(errors.DeadlinePausedError):
        waiting.expire(AT_ONCE, late)

    waiting.resume_deadline(late)

    assert waiting.record.pickup_deadline == late + HOUR
    assert waiting.record.deadline_paused_since is None
    assert kinds(waiting) == ["DeadlinePaused", "DeadlineResumed"]
    waiting.expire(AT_ONCE, late + HOUR)
    assert waiting.status == "EXPIRED"


def test_nothing_expires_while_an_answer_is_awaited(world, waiting):
    with pytest.raises(errors.DeadlinePausedError):
        waiting.expire(replace(AT_ONCE, answer_awaited=True), world.now + 2 * HOUR)


def test_time_to_collect_after_an_answer_is_never_shortened(world, waiting):
    waiting.leave_time_to_collect(world.now + 24 * HOUR, world.now)

    assert waiting.record.pickup_deadline == world.now + 24 * HOUR
    assert waiting.record.deadline_extensions == 0
    with pytest.raises(errors.GuardRefusedError):
        waiting.leave_time_to_collect(world.now + 20 * HOUR, world.now)


def test_pausing_twice_and_resuming_what_runs_are_refused(world, waiting):
    with pytest.raises(errors.GuardRefusedError):
        waiting.resume_deadline(world.now)
    waiting.pause_deadline(world.now)
    with pytest.raises(errors.DeadlinePausedError):
        waiting.pause_deadline(world.now + HOUR)
    assert waiting.version == 2
    assert waiting.record.deadline_paused_since == world.now


def test_a_dispute_during_the_pause_counts_no_hour_twice(world, waiting):
    start = world.now
    waiting.pause_deadline(start)
    waiting.open_dispute("case-1", "EMPTY", start + 2 * HOUR)
    waiting.resume_deadline(start + 5 * HOUR)
    waiting.resolve_dispute_and_resume("case-1", Resumption(), start + 10 * HOUR)

    assert waiting.record.pickup_deadline == start + HOUR + 10 * HOUR


def test_a_pause_that_outlasts_the_dispute_goes_on_after_it(world, waiting):
    start = world.now
    waiting.pause_deadline(start)
    waiting.open_dispute("case-1", "EMPTY", start + 2 * HOUR)
    waiting.resolve_dispute_and_resume("case-1", Resumption(), start + 10 * HOUR)
    with pytest.raises(errors.DeadlinePausedError):
        waiting.expire(AT_ONCE, start + 100 * HOUR)
    waiting.resume_deadline(start + 12 * HOUR)

    assert waiting.record.pickup_deadline == start + HOUR + 12 * HOUR


def test_a_pause_that_starts_during_a_dispute_adds_only_what_comes_after_it(world, waiting):
    start = world.now
    waiting.open_dispute("case-1", "EMPTY", start)
    waiting.pause_deadline(start + 3 * HOUR)
    waiting.resume_deadline(start + 5 * HOUR)
    waiting.resolve_dispute_and_resume("case-1", Resumption(), start + 10 * HOUR)

    assert waiting.record.pickup_deadline == start + HOUR + 10 * HOUR


def test_a_deadline_may_be_extended_while_it_stands_still(world, waiting):
    waiting.pause_deadline(world.now)
    waiting.extend_deadline(HOUR, world.extension(), world.now + 50 * HOUR)
    assert waiting.record.pickup_deadline == world.now + 2 * HOUR


def test_leaving_the_point_ends_the_pause(world, waiting):
    waiting.pause_deadline(world.now)
    world.move(waiting, "TRANSFER", world.hub)
    assert waiting.record.deadline_paused_since is None
    assert waiting.record.pickup_deadline is None


@pytest.mark.parametrize("overdue", [True, False])
def test_a_parcel_that_arrives_while_the_answer_is_overdue_starts_paused(world, overdue):
    parcel = Parcel(world.record("IN_TRANSIT"))
    payments = PaymentFacts(True, False, "CLAIMED_PAID", answer_overdue=overdue)
    facts = CustodyFacts(payments, arrival=world.arrival())
    world.move(parcel, "TRANSFER", world.point, facts=facts)

    assert (parcel.record.deadline_paused_since is not None) is overdue


def test_a_record_with_nothing_to_pause_is_refused(world):
    record = replace(world.record("IN_TRANSIT"), deadline_paused_since=world.now)
    with pytest.raises(errors.BrokenRecordError):
        Parcel(record)
