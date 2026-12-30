"""The states of a payment on delivery, written out from docs/domain/state-machines.md."""

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.features.pay_on_delivery.domain.record import (
    AnswerTimes,
    CodRecord,
    CodStatus,
    ConfirmedBy,
    Step,
    WaiveReason,
)
from app.features.pay_on_delivery.domain.till import till_number
from app.shared.errors import Conflict, StaleVersion, ValidationFailed
from app.shared.money import Money

NOW = datetime(2030, 3, 4, 9, tzinfo=timezone.utc)
MINUTE = timedelta(minutes=1)
TIMES = AnswerTimes(5 * MINUTE, 15 * MINUTE, 24 * 60 * MINUTE)
PERSON = uuid4()

COMMANDS = {
    "claim_paid": lambda record: record.claim_paid(uuid4(), NOW),
    "confirm": lambda record: record.confirm(ConfirmedBy.SELLER_SESSION, PERSON, NOW),
    "dispute": lambda record: record.dispute(PERSON, NOW),
    "waive": lambda record: record.waive(WaiveReason.WRONG_AMOUNT, "", PERSON, NOW),
}
LEADS_TO = {
    ("EXPECTED", "claim_paid"): "CLAIMED_PAID",
    ("EXPECTED", "confirm"): "CONFIRMED",
    ("CLAIMED_PAID", "confirm"): "CONFIRMED",
    ("CLAIMED_PAID", "dispute"): "DISPUTED",
    ("EXPECTED", "waive"): "WAIVED",
    ("CLAIMED_PAID", "waive"): "WAIVED",
    ("DISPUTED", "waive"): "WAIVED",
}
WAY_TO = {
    "EXPECTED": (),
    "CLAIMED_PAID": ("claim_paid",),
    "CONFIRMED": ("confirm",),
    "DISPUTED": ("claim_paid", "dispute"),
    "WAIVED": ("waive",),
}


def record(status: str = "EXPECTED") -> CodRecord:
    made = CodRecord.expect(uuid4(), uuid4(), Money(Decimal(500), "KES"), "55501", NOW)
    for command in WAY_TO[status]:
        COMMANDS[command](made)
    assert made.status.value == status
    return made


@pytest.mark.parametrize("status", [status.value for status in CodStatus])
@pytest.mark.parametrize("command", COMMANDS)
def test_each_command_leads_where_the_table_says_and_nowhere_else(status, command) -> None:
    made = record(status)
    before = made.version
    expected = LEADS_TO.get((status, command))
    if expected is None and command != "claim_paid":
        with pytest.raises(Conflict) as refused:
            COMMANDS[command](made)
        assert refused.value.code == "not_possible_in_this_state"
        assert refused.value.details == {"status": status}
    else:
        COMMANDS[command](made)
    assert made.status.value == expected if expected else made.status.value == status
    assert made.version == before + (expected is not None)


def test_a_claim_after_the_answer_changes_nothing() -> None:
    for status in ("CLAIMED_PAID", "CONFIRMED", "DISPUTED", "WAIVED"):
        made = record(status)
        claimed_at = made.claimed_at
        assert made.claim_paid(uuid4(), NOW + MINUTE) is False
        assert made.claimed_at == claimed_at


def test_each_answer_says_who_gave_it_and_when() -> None:
    confirmed, disputed, waived = record("CONFIRMED"), record("DISPUTED"), record("WAIVED")

    assert (confirmed.confirmed_by_kind, confirmed.confirmed_by, confirmed.confirmed_at) == (
        ConfirmedBy.SELLER_SESSION,
        PERSON,
        NOW,
    )
    assert (disputed.disputed_by, disputed.disputed_at) == (PERSON, NOW)
    assert (waived.waived_by, waived.waived_at) == (PERSON, NOW)
    assert waived.waive_reason is WaiveReason.WRONG_AMOUNT


@pytest.mark.parametrize("note", ["", "  "])
def test_another_reason_needs_words(note) -> None:
    made = record()
    with pytest.raises(ValidationFailed) as refused:
        made.waive(WaiveReason.OTHER, note, PERSON, NOW)
    assert refused.value.code == "reason_required"
    assert made.status is CodStatus.EXPECTED


def test_each_step_comes_once_at_its_time() -> None:
    made = record("CLAIMED_PAID")
    version = made.version
    moments = [
        (5 * MINUTE - timedelta(seconds=1), []),
        (5 * MINUTE, [Step.REMIND_SELLER]),
        (14 * MINUTE, []),
        (15 * MINUTE, [Step.TELL_RECIPIENT]),
        (23 * 60 * MINUTE, []),
        (24 * 60 * MINUTE, [Step.GIVE_TO_SUPPORT]),
        (99 * 60 * MINUTE, []),
    ]
    for waited, steps in moments:
        assert made.chase(TIMES, NOW + waited) == steps
    assert made.version == version
    assert made.status is CodStatus.CLAIMED_PAID


def test_steps_that_were_missed_come_together_and_in_order() -> None:
    assert record("CLAIMED_PAID").chase(TIMES, NOW + 30 * 60 * MINUTE) == list(Step)


@pytest.mark.parametrize("status", ["EXPECTED", "CONFIRMED", "DISPUTED", "WAIVED"])
def test_nothing_is_chased_without_an_open_claim(status) -> None:
    assert record(status).chase(TIMES, NOW + 30 * 60 * MINUTE) == []


def test_another_version_is_stale() -> None:
    made = record("CLAIMED_PAID")
    made.require_version(2)
    with pytest.raises(StaleVersion):
        made.require_version(1)


def test_what_is_written_down_or_printed_shows_no_till_and_no_note() -> None:
    made = record()
    made.waive(WaiveReason.OTHER, "She paid in cash", PERSON, NOW)
    for text in (repr(made), str(made.snapshot())):
        assert "55501" not in text
        assert "cash" not in text


@pytest.mark.parametrize("typed", ["55501", " 555 012 ", "555-0123"])
def test_a_till_is_kept_as_digits(typed) -> None:
    assert till_number(typed) == re.sub(r"\D", "", typed)


@pytest.mark.parametrize(
    "typed",
    [
        "",
        "5550",
        "55501234",
        "05550",
        "0712345678",
        "+55501",
        "5550a",
        "\u0665\u0665\u0665\u0660\u0661",
        "55501\n1x",
    ],
)
def test_what_is_no_till_is_refused(typed) -> None:
    with pytest.raises(ValidationFailed) as refused:
        till_number(typed)
    assert refused.value.code == "invalid_till"
