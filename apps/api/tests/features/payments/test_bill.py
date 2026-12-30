from datetime import datetime, timedelta, timezone
from decimal import Decimal
from random import Random
from uuid import UUID

import pytest

from app.features.payments.domain.bill import (
    MOST_LINES,
    BillLine,
    BillPart,
    BillStatus,
    FeeBill,
    TakenAs,
)
from app.features.payments.domain.errors import BillNotOpenError, InvalidPaymentError
from app.features.payments.domain.money import Money
from app.features.payments.domain.reference import new_reference, read_reference

NOW = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)


def part(amount: str, taken_as: TakenAs = TakenAs.NOT_SAID) -> BillPart:
    return BillPart("collect", Money(Decimal(amount), "KES"), UUID(int=70), taken_as)


def lines(*amounts: str) -> tuple[BillLine, ...]:
    return tuple(
        BillLine(UUID(int=n), Money(Decimal(amount), "KES"), (part(amount),))
        for n, amount in enumerate(amounts, 1)
    )


def bill(*amounts: str) -> FeeBill:
    return FeeBill(UUID(int=99), UUID(int=98), "1234567890", lines(*amounts), None, NOW)


def test_a_bill_is_the_sum_of_its_parcels() -> None:
    assert bill("20", "20.50", "9.50").total == Money(Decimal("50.00"), "KES")


@pytest.mark.parametrize("amounts", [[], ["0"], ["20", "0"], ["20"] * (MOST_LINES + 1)])
def test_a_bill_for_nothing_or_for_too_many_is_refused(amounts) -> None:
    with pytest.raises(InvalidPaymentError):
        bill(*amounts)


def test_a_parcel_is_on_it_once() -> None:
    [line] = lines("20")
    with pytest.raises(InvalidPaymentError):
        FeeBill(UUID(int=99), UUID(int=98), "1", (line, line), None, NOW)


def test_it_is_paid_once_and_late_money_still_pays_one_that_was_given_up() -> None:
    given_up = bill("20")
    given_up.close(NOW)
    with pytest.raises(BillNotOpenError):
        given_up.close(NOW)
    given_up.pay(UUID(int=1), NOW + timedelta(hours=1))
    assert (given_up.status, given_up.paid_by) == (BillStatus.PAID, UUID(int=1))
    for change in (lambda: given_up.pay(UUID(int=2), NOW), lambda: given_up.close(NOW)):
        with pytest.raises(BillNotOpenError):
            change()


def test_a_slip_of_the_finger_never_names_another_bill() -> None:
    draw = Random(7)  # noqa: S311
    for _ in range(50):
        right = new_reference(draw.randrange)
        assert len(right) == 10
        assert read_reference(right) == right
        for place in range(10):
            for digit in "0123456789".replace(right[place], ""):
                assert read_reference(right[:place] + digit + right[place + 1 :]) is None
            swapped = right[:place] + right[place : place + 2][::-1] + right[place + 2 :]
            assert swapped == right or read_reference(swapped) is None


@pytest.mark.parametrize("written", ["{0} {1}", " {0}-{1} ", "{0}/{1}.", "{0}{1}"])
def test_spaces_and_strokes_do_no_harm(written) -> None:
    right = new_reference(Random(3).randrange)  # noqa: S311
    assert read_reference(written.format(right[:4], right[4:])) == right


@pytest.mark.parametrize("typed", ["", "0712345678", "MAMA MBOGA", "1" * 13, "٣" * 10, "1" * 500])
def test_what_people_type_instead_names_no_bill(typed) -> None:
    assert read_reference(typed) is None


@pytest.mark.parametrize("parts", [(), (part("19"),), (part("20"), part("1"))])
def test_the_parts_of_a_price_add_up_to_it(parts) -> None:
    line = BillLine(UUID(int=1), Money(Decimal("20"), "KES"), parts)
    with pytest.raises(InvalidPaymentError):
        FeeBill(UUID(int=99), UUID(int=98), "1", (line,), None, NOW)
