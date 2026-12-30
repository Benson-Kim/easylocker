"""The file is what a person hands in. It can be anything."""

from datetime import date
from decimal import Decimal

import pytest

from app.features.payments.domain.portal import (
    MOST_CHARACTERS,
    PortalFileError,
    PortalKind,
    read_statement,
)

HEAD = (
    "Receipt No.,Completion Time,Details,Transaction Status,Paid In,Withdrawn,Balance,Reason Type"
)
PAID = "TLS0000001,2026-12-01 10:00:00,Pay Bill from 2547***999,Completed,130.00,,130.00,Pay Bill"
REVERSED = (
    "TLS0000002,2026-12-02 10:00:00,Reversal of TLS0000001,Completed,,-130.00,0.00,"
    "Business Reversal"
)


def read(*rows: str, head: str = HEAD, before: str = "", shortcode: str | None = "600100"):
    text = f"{before}{head}\n" + "\n".join(rows)
    return read_statement(text, date(2026, 12, 1), date(2027, 1, 1), shortcode)


def problem(*rows: str, **changes) -> str:
    with pytest.raises(PortalFileError) as raised:
        read(*rows, **changes)
    return raised.value.problem.value


def test_rows_become_lines_without_names_or_phones() -> None:
    found = read(PAID, REVERSED)
    first, second = found.lines
    assert (first.amount, first.is_out, first.kind) == (Decimal("130.00"), False, "payment")
    assert (second.amount, second.is_out, second.kind) == (Decimal("130.00"), True, "reversal")
    assert (second.about, found.is_unbroken) == ("TLS0000001", True)
    assert "TLS" not in repr(found.lines[0])


@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
def test_other_separators_dates_and_rows_above_the_headings(delimiter) -> None:
    head = HEAD.replace(",", delimiter)
    row = PAID.replace("2026-12-01 10:00:00", "01/12/2026 10:00:00").replace(",", delimiter)
    above = "\ufeffM-PESA Statement\nShort Code: 600100\n\n"
    assert read(row, head=head, before=above).lines[0].at.day == 1


def test_rows_twice_count_once_and_others_are_left_out() -> None:
    declined = PAID.replace("TLS0000001", "TLS0000009").replace("Completed", "Declined")
    found = read(PAID, PAID, declined)
    assert (len(found.lines), found.repeated, found.not_completed) == (1, 1, 1)


def test_one_receipt_that_says_two_things_is_refused() -> None:
    assert problem(PAID, PAID.replace("130.00,,130.00", "13.00,,130.00")) == "rows_disagree"


def test_another_month_is_refused_with_its_rows() -> None:
    with pytest.raises(PortalFileError) as raised:
        read(PAID, PAID.replace("TLS0000001", "TLS0000003").replace("2026-12-01", "2026-11-30"))
    assert (raised.value.problem.value, raised.value.rows) == ("wrong_month", (3,))


@pytest.mark.parametrize(
    "row",
    [
        PAID.replace("TLS0000001", "=HYPERLINK(1)"),
        PAID.replace("TLS0000001", "+254712000999"),
        PAID.replace("130.00,,", "=1+1,,"),
        PAID.replace("130.00,,", "1e5,,"),
        PAID.replace("130.00,,", "NaN,,"),
        PAID.replace("130.00,,", "-130.00,,"),
        PAID.replace("130.00,,", "130.00,130.00,"),
        PAID.replace("130.00,,", "0,,"),
        PAID.replace("2026-12-01 10:00:00", "yesterday"),
        "TLS0000001",
    ],
)
def test_a_row_that_cannot_be_read_refuses_the_whole_file(row) -> None:
    assert problem(REVERSED, row) == "unreadable_rows"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("PK\x03\x04", "not_a_table"),
        ("%PDF-1.7", "not_a_table"),
        (f"{HEAD}\n\x00", "not_a_table"),
        ("hello", "no_headings"),
        ("a,b\n" * 50, "no_headings"),
        (HEAD, "empty"),
        ("x" * (MOST_CHARACTERS + 1), "too_long"),
        (f"{HEAD}\n" + "x\n" * 21_000, "too_long"),
        (f'{HEAD}\n"' + "x" * 200_000, "not_a_table"),
    ],
)
def test_what_is_no_statement(text, expected) -> None:
    with pytest.raises(PortalFileError) as raised:
        read_statement(text, date(2026, 12, 1), date(2027, 1, 1), None)
    assert raised.value.problem.value == expected


def test_the_statement_of_another_paybill() -> None:
    assert problem(PAID, before="Short Code: 600999\n") == "other_short_code"


def test_a_row_that_was_taken_out_breaks_the_balances() -> None:
    third = PAID.replace("TLS0000001", "TLS0000003").replace(",130.00,Pay", ",260.00,Pay")
    second = PAID.replace("TLS0000001", "TLS0000004")
    assert read(second, third).is_unbroken is True
    assert read(third, second).is_unbroken is True
    assert read(PAID, REVERSED, third).is_unbroken is False
    assert read(PAID.replace("130.00,Pay", ",Pay")).is_unbroken is False


def test_what_calls_itself_a_charge_is_one_only_when_m_pesa_says_so_and_it_is_small() -> None:
    def kind(details: str, amount: str, reason: str) -> PortalKind:
        row = f"TLS0000005,2026-12-03 10:00:00,{details},Completed,,{amount},0,{reason}"
        return read(row).lines[0].kind

    assert kind("x", "34.00", "Pay Bill Charge") is PortalKind.CHARGE
    assert kind("charge", "34.00", "Business Transfer") is PortalKind.OTHER
    assert kind("x", "50000.00", "Pay Bill Charge") is PortalKind.OTHER
    assert kind("Reversal charge", "34.00", "Pay Bill Charge") is PortalKind.REVERSAL
