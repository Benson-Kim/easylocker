import random

from easylocker_rules import generate_tracking_number, parse_tracking_number


def _numbers(count: int) -> list[str]:
    source = random.Random(20261224)  # noqa: S311
    return [generate_tracking_number(source.randrange) for _ in range(count)]


def test_every_single_digit_error_is_caught() -> None:
    for number in _numbers(50):
        for index, original in enumerate(number):
            for digit in "0123456789":
                if digit != original:
                    changed = number[:index] + digit + number[index + 1 :]
                    assert parse_tracking_number(changed) is None


def test_every_swap_of_neighbouring_digits_is_caught() -> None:
    for number in _numbers(200):
        for index in range(len(number) - 1):
            first, second = number[index], number[index + 1]
            if first != second:
                swapped = number[:index] + second + first + number[index + 2 :]
                assert parse_tracking_number(swapped) is None
