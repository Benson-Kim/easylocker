"""The states of a payment on delivery, written out from docs/domain/state-machines.md."""

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from devdb.written import without_random

from app.features.pay_on_delivery.domain.payee import (
    Payee,
    PayeeKind,
    payee_name,
    pochi_number,
    till_number,
)
from app.features.pay_on_delivery.domain.record import (
    AnswerTimes,
    Channel,
    CodRecord,
    CodStatus,
    ConfirmedBy,
    Settlement,
    Step,
    WaiveReason,
)
from app.shared.errors import Conflict, StaleVersion, ValidationFailed
from app.shared.money import Money

NOW = datetime(2030, 3, 4, 9, tzinfo=timezone.utc)
MINUTE = timedelta(minutes=1)
TIMES = AnswerTimes(
    5 * MINUTE, 15 * MINUTE, 24 * 60 * MINUTE, 8 * 24 * 60 * MINUTE, 24 * 60 * MINUTE
)
PERSON = uuid4()

COMMANDS = {
    "claim_paid": lambda record: record.claim_paid(uuid4(), NOW, 3, NOW),
    "confirm": lambda record: record.confirm(ConfirmedBy.SELLER_SESSION, PERSON, NOW),
    "dispute": lambda record: record.dispute(PERSON, NOW),
    "waive": lambda record: record.waive(WaiveReason.WRONG_AMOUNT, "", PERSON, NOW),
}
LEADS_TO = {
    ("EXPECTED", "claim_paid"): "CLAIMED_PAID",
    ("EXPECTED", "confirm"): "CONFIRMED",
    ("CLAIMED_PAID", "confirm"): "CONFIRMED",
    ("CLAIMED_PAID", "dispute"): "DISPUTED",
    ("DISPUTED", "claim_paid"): "CLAIMED_PAID",
    ("DISPUTED", "confirm"): "CONFIRMED",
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
    made = CodRecord.expect(
        uuid4(), uuid4(), Money(Decimal(500), "KES"), Payee(PayeeKind.TILL, "55501", None), NOW
    )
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
    for status in ("CLAIMED_PAID", "CONFIRMED", "WAIVED"):
        made = record(status)
        claimed_at = made.claimed_at
        assert made.claim_paid(uuid4(), NOW, 3, NOW + MINUTE) is False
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
        (8 * 24 * 60 * MINUTE, [Step.END_WAIT]),
        (99 * 24 * 60 * MINUTE, []),
    ]
    for waited, steps in moments:
        assert made.chase(TIMES, NOW + waited) == steps
    assert made.version == version
    assert made.status is CodStatus.CLAIMED_PAID


def test_steps_that_were_missed_come_together_and_in_order() -> None:
    assert record("CLAIMED_PAID").chase(TIMES, NOW + 9 * 24 * 60 * MINUTE) == list(Step)[:4]


@pytest.mark.parametrize("status", ["EXPECTED", "CONFIRMED", "DISPUTED", "WAIVED"])
def test_nothing_is_chased_without_an_open_claim(status) -> None:
    assert record(status).chase(TIMES, NOW + 30 * 60 * MINUTE) == []


def test_a_claim_that_is_made_again_starts_every_step_again() -> None:
    made = record("CLAIMED_PAID")
    made.chase(TIMES, NOW + 9 * 24 * 60 * MINUTE)
    assert not made.holds_time_still
    made.dispute(PERSON, NOW)
    later = NOW + 10 * 24 * 60 * MINUTE

    assert made.claim_paid(uuid4(), NOW, 3, later)

    assert made.holds_time_still
    assert made.chase(TIMES, later + 5 * MINUTE) == [Step.REMIND_SELLER]


def test_whether_the_seller_was_asked_belongs_to_one_claim() -> None:
    made = record("CLAIMED_PAID")
    version = made.version
    assert made.seller_was_not_reached(1, NOW)
    assert made.seller_was_asked(1, Channel.SMS, NOW + MINUTE)
    assert (made.seller_asked_at, made.seller_ask_failed_at) == (NOW + MINUTE, None)
    assert not made.seller_was_not_reached(1, NOW)
    assert not made.seller_was_asked(1, Channel.PUSH, NOW + 2 * MINUTE)
    made.dispute(PERSON, NOW)
    made.claim_paid(uuid4(), NOW, 3, NOW)

    assert made.seller_asked_at is None
    assert not made.seller_was_asked(1, Channel.SMS, NOW)
    assert made.version == version + 2


def test_a_claim_is_never_made_after_it_was_heard() -> None:
    made = record()
    made.claim_paid(uuid4(), NOW + MINUTE, 3, NOW)
    assert made.claim_made_at == NOW


def test_the_last_claim_is_the_last() -> None:
    made = record("DISPUTED")
    assert made.claim_paid(uuid4(), NOW, 2, NOW)
    made.dispute(PERSON, NOW)
    assert not made.claim_paid(uuid4(), NOW, 2, NOW)
    assert made.status is CodStatus.DISPUTED


@pytest.mark.parametrize(
    ("way", "opens"),
    [
        ((), False),
        (("waive",), False),
        (("confirm",), True),
        (("claim_paid",), True),
        (("claim_paid", "dispute"), True),
        (("claim_paid", "waive"), True),
    ],
)
def test_whatever_the_seller_answered_a_claim_has_to_be_settled(way, opens) -> None:
    made = record()
    for command in way:
        COMMANDS[command](made)
    version = made.version

    steps = made.chase_settlement(TIMES, NOW)

    assert steps == ([Step.OPEN_SETTLEMENT] if opens else [])
    assert made.is_to_settle is opens
    assert made.version == version
    after_a_day = made.chase_settlement(TIMES, NOW + 24 * 60 * MINUTE)
    assert after_a_day == ([Step.SETTLEMENT_TO_SUPPORT] if opens else [])


def test_settling_ends_it_once_and_keeps_the_answer() -> None:
    made = record("CONFIRMED")
    with pytest.raises(Conflict):
        made.settle(Settlement.PAID_BACK, "By phone", PERSON, NOW)
    made.open_settlement(NOW)
    with pytest.raises(ValidationFailed):
        made.settle(Settlement.PAID_BACK, " ", PERSON, NOW)
    made.settle(Settlement.PAID_BACK, "By phone", PERSON, NOW)

    assert (made.is_to_settle, made.status) == (False, CodStatus.CONFIRMED)
    assert "By phone" not in repr(made) + str(made.snapshot())
    assert made.chase_settlement(TIMES, NOW + 99 * 24 * 60 * MINUTE) == []
    for again in (
        lambda: made.settle(Settlement.NOT_RECOVERED, "Again", PERSON, NOW),
        lambda: made.say_repaid(PERSON, NOW),
    ):
        with pytest.raises(Conflict):
            again()


def test_another_version_is_stale() -> None:
    made = record("CLAIMED_PAID")
    made.require_version(2)
    with pytest.raises(StaleVersion):
        made.require_version(1)


def test_what_is_written_down_or_printed_shows_no_till_and_no_note() -> None:
    made = record()
    made.waive(WaiveReason.OTHER, "She paid in cash", PERSON, NOW)
    for text in (repr(made), str(made.snapshot())):
        assert "55501" not in without_random(text)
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


@pytest.mark.parametrize(
    "typed", ["0712 000 999", "+254712000999", "254 712-000-999", "0112000999"]
)
def test_a_pochi_number_is_a_kenyan_mobile_number(typed) -> None:
    assert re.fullmatch(r"\+254[17][0-9]{8}", pochi_number(typed))


@pytest.mark.parametrize(
    "typed", ["", "55501", "071200099", "0202000999", "+40712000999", "400200"]
)
def test_what_is_no_mobile_number_is_no_pochi(typed) -> None:
    with pytest.raises(ValidationFailed) as refused:
        pochi_number(typed)
    assert refused.value.code == "invalid_pochi"


@pytest.mark.parametrize(
    "typed", ["Mama Njeri  Shoes", "J.K. Stores 254", "A/C Repairs", "Ng'ang'a"]
)
def test_a_payees_name_is_kept_as_typed(typed) -> None:
    assert payee_name(typed) == " ".join(typed.split())


@pytest.mark.parametrize(
    "typed",
    [
        "N",
        "12",
        "Pay 0712 000 999",
        "Pay 0 7 1 2 0 0 0 9 9 9",
        "duka.co.ke",
        "www.duka",
        "https://x.y",
        "me@duka",
        "Mama\u202eNjeri",
        "N" * 81,
    ],
)
def test_a_name_that_leads_a_buyer_elsewhere_is_refused(typed) -> None:
    with pytest.raises(ValidationFailed) as refused:
        payee_name(typed)
    assert refused.value.code == "invalid_payee_name"


def test_a_payee_never_prints_its_number_or_name() -> None:
    printed = repr(Payee.pochi("0712000999", "Mama Njeri", declared=True))
    assert "712000999" not in printed
    assert "Njeri" not in printed
