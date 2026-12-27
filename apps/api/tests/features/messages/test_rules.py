from datetime import date, datetime, timedelta, timezone
from itertools import permutations
from zoneinfo import ZoneInfo

import pytest

from app.features.messages.domain.expected_day import Pace, WorkingDays
from app.features.messages.domain.failure import Failure, Unsent
from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.message import (
    About,
    Accepted,
    AttemptStatus,
    MessageStateError,
    MessageStatus,
    NoAnswer,
    OutgoingMessage,
    Refused,
    Report,
)
from app.features.messages.domain.quiet_hours import QuietHours
from app.features.messages.domain.routes import (
    DISTRUST,
    FAULTS_IN_A_ROW,
    LONGEST_FOR_A_SECOND,
    PHONE_OFF_WAIT,
    REST,
    Next,
    Route,
    next_step,
)

NAIROBI = ZoneInfo("Africa/Nairobi")
NOW = datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
MINUTE = timedelta(minutes=1)


def at(text: str) -> datetime:
    """A moment by the clock on a wall in Nairobi."""
    return datetime.fromisoformat(text).replace(tzinfo=NAIROBI).astimezone(timezone.utc)


def new(kind: Kind = Kind.CODE_AT_SHOP) -> OutgoingMessage:
    return OutgoingMessage.of("key", kind, About(), Language.ENGLISH, NOW, NOW, {})


def tried(message: OutgoingMessage, provider: str, answer, now: datetime = NOW):
    attempt = message.begin(provider, "78", now, named_by_us=True)
    message.answered(attempt.id, answer, now)
    return attempt


def arrived(attempt) -> Report:
    return Report(attempt.reference)


def failed(attempt, because: Failure = Failure.NOT_SAID) -> Report:
    return Report(attempt.reference, because)


def test_a_message_is_delivered_only_when_a_report_says_so() -> None:
    message = new()
    attempt = tried(message, "one", Accepted("r"))
    assert message.status is MessageStatus.ACCEPTED
    assert message.reported(attempt.id, arrived(attempt), NOW)
    assert (message.status, message.delivered_at) == (MessageStatus.DELIVERED, NOW)


def test_the_same_report_again_changes_nothing() -> None:
    message = new()
    attempt = tried(message, "one", Accepted("r"))
    message.reported(attempt.id, arrived(attempt), NOW)
    version = message.version
    assert not message.reported(attempt.id, arrived(attempt), NOW + MINUTE)
    assert not message.reported(attempt.id, failed(attempt), NOW + MINUTE)
    assert (message.version, message.delivered_at) == (version, NOW)


def test_delivered_after_failed_wins_also_when_we_had_given_up() -> None:
    message = new()
    attempt = tried(message, "one", Accepted("r"))
    message.reported(attempt.id, failed(attempt), NOW)
    message.give_up(NOW)
    assert message.status is MessageStatus.NOT_DELIVERED
    assert message.reported(attempt.id, arrived(attempt), NOW + MINUTE)
    assert message.status is MessageStatus.DELIVERED


def test_a_report_can_come_before_the_answer() -> None:
    message = new()
    attempt = message.begin("one", "78", NOW, named_by_us=True)
    assert message.reported(attempt.id, arrived(attempt), NOW)
    message.answered(attempt.id, Accepted("r", 1), NOW)
    assert message.status is MessageStatus.DELIVERED
    assert (attempt.status, attempt.parts) == (AttemptStatus.DELIVERED, 1)


def test_a_late_failure_of_the_first_does_not_stop_the_second() -> None:
    message = new()
    first = tried(message, "one", Accepted("a"))
    message.report_missing(first.id, NOW)
    second = tried(message, "two", Accepted("b"))
    message.reported(first.id, failed(first), NOW)
    assert message.status is MessageStatus.ACCEPTED
    message.reported(second.id, arrived(second), NOW)
    assert message.status is MessageStatus.DELIVERED


def test_every_order_of_reports_ends_delivered_when_one_says_so() -> None:
    for order in permutations(range(4)):
        message = new()
        first = tried(message, "one", Accepted("a"))
        message.report_missing(first.id, NOW)
        second = tried(message, "two", Accepted("b"))
        reports = [
            (first, failed(first)),
            (first, arrived(first)),
            (second, failed(second)),
            (second, failed(second)),
        ]
        for index in order:
            attempt, report = reports[index]
            message.reported(attempt.id, report, NOW)
        assert message.status is MessageStatus.DELIVERED, order


def test_a_text_with_a_code_is_never_kept() -> None:
    with pytest.raises(MessageStateError):
        new(Kind.CODE_AT_SHOP).write(1, "Code 482916")
    new(Kind.COMING).write(1, "On its way")


def test_two_tries_never_run_at_once() -> None:
    message = new()
    message.begin("one", "78", NOW, named_by_us=True)
    with pytest.raises(MessageStateError):
        message.begin("two", "78", NOW, named_by_us=True)


@pytest.mark.parametrize(
    ("answer", "ends"),
    [
        (Refused(Failure.WRONG_NUMBER), MessageStatus.NOT_DELIVERED),
        (NoAnswer(), MessageStatus.UNKNOWN),
    ],
)
def test_what_may_have_arrived_is_unknown_and_not_failed(answer, ends) -> None:
    message = new()
    tried(message, "one", answer)
    message.give_up(NOW)
    assert message.status is ends


def test_a_message_nobody_needs_is_withdrawn() -> None:
    message = new(Kind.COMING)
    message.withdraw(Unsent.NOT_NEEDED, NOW)
    assert (message.status, message.unsent) == (MessageStatus.WITHDRAWN, Unsent.NOT_NEEDED)
    with pytest.raises(MessageStateError):
        message.give_up(NOW)


def step(message, *routes, now=NOW, most_sends=3):
    return next_step(message, routes, now, most_sends=most_sends)


def test_the_preferred_provider_goes_first_and_then_the_other() -> None:
    message, one, two = new(), Route("one"), Route("two")
    assert step(message, one, two).provider == "one"
    first = tried(message, "one", Accepted("a"))
    message.report_missing(first.id, NOW)
    assert step(message, one, two).provider == "two"
    second = tried(message, "two", Accepted("b"))
    message.report_missing(second.id, NOW)
    assert step(message, one, two).what is Next.GIVE_UP


def test_a_fault_of_the_provider_does_not_use_up_its_turn() -> None:
    message, one, two = new(), Route("one"), Route("two")
    tried(message, "one", Refused(Failure.NO_CREDIT))
    tried(message, "two", Refused(Failure.UNREACHABLE))
    assert message.sends == 0
    assert step(message, one, two).what is Next.SEND


def test_a_number_that_both_refuse_is_given_up_at_once() -> None:
    message = new()
    tried(message, "one", Refused(Failure.WRONG_NUMBER))
    tried(message, "two", Refused(Failure.WRONG_NUMBER))
    assert step(message, Route("one"), Route("two")).what is Next.GIVE_UP


def test_a_provider_rests_after_faults_in_a_row_and_works_again() -> None:
    route = Route("one")
    for _ in range(FAULTS_IN_A_ROW - 1):
        route.failed(Failure.UNREACHABLE, NOW)
    assert not route.is_resting(NOW)
    route.failed(Failure.UNREACHABLE, NOW)
    assert route.is_resting(NOW)
    assert step(new(), route, Route("two")).provider == "two"
    assert step(new(), route).what is Next.WAIT
    assert step(new(), route, now=NOW + REST).provider == "one"
    route.failed(Failure.UNREACHABLE, NOW + REST)
    assert route.is_resting(NOW + REST)
    assert route.worked()
    assert not route.is_resting(NOW + REST)


@pytest.mark.parametrize(
    ("arrived", "judged", "lost"), [(0, 9, False), (0, 10, True), (4, 10, True), (5, 10, False)]
)
def test_a_provider_that_takes_everything_and_delivers_little_goes_last(
    arrived, judged, lost
) -> None:
    route = Route("one")
    assert route.judge(arrived, judged, NOW) is lost
    assert (step(new(), route, Route("two")).provider == "two") is lost
    assert step(new(), route).provider == "one"
    assert not route.is_distrusted(NOW + DISTRUST)


def test_a_phone_that_was_off_gets_it_again_later_and_not_for_ever() -> None:
    message, one, two = new(), Route("one"), Route("two")
    now = NOW
    for provider in ("one", "two"):
        attempt = tried(message, provider, Accepted(provider), now)
        message.reported(attempt.id, failed(attempt, Failure.PHONE_OFF), now)
    waits = step(message, one, two, now=now)
    assert (waits.what, waits.after) == (Next.WAIT, PHONE_OFF_WAIT)
    now += PHONE_OFF_WAIT
    assert step(message, one, two, now=now).what is Next.SEND
    attempt = tried(message, "one", Accepted("third"), now)
    message.reported(attempt.id, failed(attempt, Failure.PHONE_OFF), now)
    assert step(message, one, two, now=now + PHONE_OFF_WAIT).what is Next.GIVE_UP


def test_nobody_waits_for_a_second_provider_that_is_down_all_day() -> None:
    message, one, two = new(), Route("one"), Route("two", rests_until=NOW + timedelta(days=1))
    first = tried(message, "one", Accepted("a"))
    message.report_missing(first.id, NOW)
    assert step(message, one, two).what is Next.WAIT
    later = NOW + LONGEST_FOR_A_SECOND + MINUTE
    assert step(message, one, two, now=later).what is Next.GIVE_UP


def test_a_number_that_no_provider_serves_is_given_up() -> None:
    assert step(new()).what is Next.GIVE_UP


QUIET = QuietHours(20, 8, NAIROBI)


@pytest.mark.parametrize(
    ("now", "then"),
    [
        ("2027-01-05T07:59:59", "2027-01-05T08:00"),
        ("2027-01-05T08:00", "2027-01-05T08:00"),
        ("2027-01-05T19:59:59", "2027-01-05T19:59:59"),
        ("2027-01-05T20:00", "2027-01-06T08:00"),
        ("2027-01-05T23:59:59", "2027-01-06T08:00"),
        ("2027-01-06T00:00", "2027-01-06T08:00"),
        ("2026-12-31T23:59", "2027-01-01T08:00"),
    ],
)
def test_quiet_hours_over_midnight(now, then) -> None:
    assert QUIET.next_moment(at(now)) == at(then)
    assert QUIET.contain(at(now)) is (now != then)


def test_quiet_hours_within_a_day_and_none_at_all() -> None:
    noon = QuietHours(12, 14, NAIROBI)
    assert noon.next_moment(at("2027-01-05T13:30")) == at("2027-01-05T14:00")
    assert noon.next_moment(at("2027-01-05T14:00")) == at("2027-01-05T14:00")
    never = QuietHours(8, 8, NAIROBI)
    assert not any(never.contain(NOW + timedelta(hours=hour)) for hour in range(24))


PACE = Pace(days=1, cut_off=17, late_from=15, last_hour=18)
CALENDAR = WorkingDays(NAIROBI, {"12-25", "12-26", "01-01", "2027-03-26"})


@pytest.mark.parametrize(
    ("left", "expected"),
    [
        ("2027-01-05T10:00", date(2027, 1, 6)),
        ("2027-01-05T16:59", date(2027, 1, 6)),
        ("2027-01-05T17:00", date(2027, 1, 7)),
        ("2027-01-09T10:00", date(2027, 1, 11)),
        ("2027-01-10T10:00", date(2027, 1, 12)),
        ("2026-12-24T10:00", date(2026, 12, 28)),
        ("2026-12-31T18:00", date(2027, 1, 4)),
        ("2027-03-25T10:00", date(2027, 3, 27)),
    ],
)
def test_the_expected_day_skips_sundays_and_closed_days(left, expected) -> None:
    assert PACE.expected(at(left), CALENDAR) == expected


def test_a_parcel_is_late_from_the_afternoon_of_its_day() -> None:
    day = date(2027, 1, 6)

    def late(now: str, *, is_out: bool = False) -> bool:
        return PACE.is_late(day, at(now), CALENDAR, is_out=is_out)

    assert not late("2027-01-05T23:00")
    assert not late("2027-01-06T14:59")
    assert late("2027-01-06T15:00")
    assert not late("2027-01-06T15:00", is_out=True)
    assert late("2027-01-06T18:00", is_out=True)
    assert late("2027-01-07T07:00")
    assert not late("2027-01-10T16:00")


def test_the_new_day_is_the_next_it_can_come_on() -> None:
    def day(now: str) -> date:
        return PACE.new_day(at(now), CALENDAR, is_out=False)

    assert day("2027-01-06T15:00") == date(2027, 1, 7)
    assert day("2027-01-07T08:00") == date(2027, 1, 7)
    assert day("2027-01-09T15:00") == date(2027, 1, 11)
    assert day("2026-12-24T15:00") == date(2026, 12, 28)


def test_a_calendar_that_is_closed_for_ever_does_not_hang() -> None:
    shut = {f"{month:02d}-{day:02d}" for month in range(1, 13) for day in range(1, 32)}
    assert WorkingDays(NAIROBI, shut).after(date(2027, 1, 5)) > date(2027, 1, 5)
