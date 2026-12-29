import string

import pytest

from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.wording import is_gsm, septets
from ussd_gateway.flows.is_it_ours import sort_of
from ussd_gateway.words import LONGEST_SCREEN, WORDS, Extra, say, screen

LONGEST = {
    "phone": "0712345678",
    "days": 14,
    "parcel": "44156",
    "amount": "KES 100,000.50",
    "payee": "01",
    "reference": "72NB WSJN",
    "number": "44156",
    "seller": "Wanjiku Fashion Hous",
    "day": "Jumatano 30 Sep 18:30",
}
EVERY = [(name, language) for name in WORDS for language in Language]


@pytest.mark.parametrize(("name", "language"), EVERY)
def test_every_sentence_fits_a_screen_and_shows_on_every_phone(name, language) -> None:
    text = say(language, name, **LONGEST)
    assert is_gsm(text)
    assert septets(text) <= LONGEST_SCREEN
    assert "{" not in text


def test_both_languages_need_the_same_facts() -> None:
    def fields(text: str) -> set[str | None]:
        return {name for _, name, _, _ in string.Formatter().parse(text) if name}

    for name, (english, swahili) in WORDS.items():
        assert fields(english) == fields(swahili), name


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("question", ["paid.sure", "paid.sure_no_payee"])
def test_the_question_about_money_keeps_its_answers(question, language) -> None:
    lines = [say(language, name, **LONGEST) for name in (question, "paid.yes", "paid.no", "back")]
    assert septets("\n".join(lines)) <= LONGEST_SCREEN


@pytest.mark.parametrize("language", list(Language))
def test_a_full_list_of_payments_fits(language) -> None:
    lines = [say(language, "paid.which"), *["1 44156 KES 100,000.50"] * 4, say(language, "back")]
    assert septets("\n".join(lines)) <= LONGEST_SCREEN


@pytest.mark.parametrize("language", list(Language))
def test_the_offer_of_more_time_keeps_the_new_day_the_price_and_the_answer(language) -> None:
    names = ("parcel", "time.new", "time.free", "time.yes", "back")
    text = "\n".join(say(language, name, **LONGEST) for name in names)
    assert septets(text) <= LONGEST_SCREEN


@pytest.mark.parametrize("language", list(Language))
def test_a_full_list_of_parcels_fits(language) -> None:
    lines = [say(language, "mine.which"), *["1 44156 Wanjiku Fashion Hous"] * 4]
    assert septets("\n".join([*lines, say(language, "back")])) <= LONGEST_SCREEN


@pytest.mark.parametrize("language", list(Language))
def test_one_message_that_we_sent_and_what_we_never_ask_always_fit(language) -> None:
    line = f"Jumatano 30 Sep 18:30 {say(language, 'sent.account')}"
    lines = [say(language, "sent.title"), line, say(language, "sent.never")]
    assert septets("\n".join(lines)) <= LONGEST_SCREEN


def test_what_can_go_goes_from_the_end() -> None:
    lines = ["a" * 100, Extra("b" * 40), Extra("c" * 40), "d" * 10]
    assert screen(lines) == f"{'a' * 100}\n{'b' * 40}\n{'d' * 10}"


def test_every_kind_of_message_has_a_sort() -> None:
    assert {sort_of(kind.value) for kind in Kind} == {"code", "money", "account", "parcel"}
    assert sort_of("sign_in_code") == "code"
    assert sort_of("coming") == "parcel"
