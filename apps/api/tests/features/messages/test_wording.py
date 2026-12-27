import string
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

import pytest

from app.features.messages.domain.kinds import CODES, Kind, Language
from app.features.messages.domain.opening_words import opening_words
from app.features.messages.domain.templates import TEMPLATES, MissingField, render
from app.features.messages.domain.wording import (
    BASIC,
    EXTENDED,
    LONGEST_NAME,
    is_gsm,
    parts_of,
    plain,
    safe_name,
    septets,
)

NAIROBI = ZoneInfo("Africa/Nairobi")
LONG_HOURS = opening_words([[(time(8, 30), time(18, 30))]] * 5 + [[(time(9), time(13, 30))], []])
LONGEST = {
    "shop": "Wanjiku Fashion Hous",
    "parcel": "44156",
    "place": "Mama Njeri Supermarket A",
    "landmark": "opposite Total petrol st",
    "hours": LONG_HOURS,
    "until": datetime(2027, 1, 30, 15, 30, tzinfo=timezone.utc),
    "day": date(2027, 1, 30),
    "code": "482916",
    "help": "0712345678",
    "amount": "KES 100,000.50",
    "till": "01",
    "said_at": datetime(2027, 1, 30, 15, 30, tzinfo=timezone.utc),
    "minutes": 10,
    "count": 12,
    "parcels": "44156, 90215, 77340 +9",
    "sealed": None,
    "number": 25,
    "on_the_road": None,
    "goods": {"en": "food supplements", "sw": "bidhaa za usafi"},
    "reason": {"en": "they do not want it now", "sw": "hakitaki tena"},
}
EVERY = [(kind, language) for kind in Kind for language in Language]


@pytest.mark.parametrize(("kind", "language"), EVERY)
def test_every_message_has_one_part_also_with_the_longest_names(kind, language) -> None:
    text = render(kind, language, LONGEST, NAIROBI).text
    assert is_gsm(text)
    assert parts_of(text) == 1, (len(text), text)
    assert "{" not in text


@pytest.mark.parametrize(("kind", "language"), EVERY)
def test_every_message_says_what_it_has_to_when_little_is_known(kind, language) -> None:
    little = {**LONGEST, "help": None, "landmark": None, "hours": None, "till": None}
    little |= {"said_at": None, "count": None}
    text = render(kind, language, little, NAIROBI).text
    assert parts_of(text) == 1
    assert "None" not in text
    assert "  " not in text


@pytest.mark.parametrize("language", list(Language))
def test_a_place_lost_on_the_road_is_said_in_one_part(language) -> None:
    text = render(Kind.PLACE_LOST, language, {**LONGEST, "on_the_road": "yes"}, NAIROBI).text
    assert parts_of(text) == 1
    assert "Mama Njeri Supermarket A" in text


def test_templates_have_no_links() -> None:
    for template in TEMPLATES.values():
        for pieces in template.pieces.values():
            text = "".join(piece.text for piece in pieces).lower()
            assert not any(part in text for part in ("http", "www.", ".com", ".co.ke", "%"))


@pytest.mark.parametrize("language", list(Language))
def test_no_message_with_a_code_names_an_amount(language) -> None:
    for kind, template in TEMPLATES.items():
        text = "".join(piece.text for piece in template.pieces[language])
        assert ("{code}" in text) is (kind in CODES), kind
        assert not ("{code}" in text and "{amount}" in text), kind


@pytest.mark.parametrize("language", list(Language))
def test_a_message_to_a_buyer_starts_with_the_shop_they_know(language) -> None:
    text = render(Kind.CODE_AT_SHOP, language, LONGEST, NAIROBI).text
    assert text.startswith("Wanjiku Fashion Hous: ")
    for needed in ("44156", "Mama Njeri Supermarket A", "482916", "18:30"):
        assert needed in text


def test_the_code_message_with_usual_names_says_everything() -> None:
    usual = {
        **LONGEST,
        "shop": "Njeri Fabrics",
        "place": "Mama Njeri Shop",
        "landmark": "near Kapsoya Primary",
        "hours": opening_words([[(time(8), time(19))]] * 6 + [[]]),
    }
    assert render(Kind.CODE_AT_SHOP, Language.ENGLISH, usual, NAIROBI).text == (
        "Njeri Fabrics: parcel 44156 is at Mama Njeri Shop, near Kapsoya Primary."
        " Open Mon-Sat 8:00-19:00. Collect by Sat 30 Jan 18:30. Code 482916."
    )


def test_a_text_that_lacks_what_it_must_say_is_a_mistake_of_ours() -> None:
    with pytest.raises(MissingField):
        render(Kind.CODE_AT_SHOP, Language.ENGLISH, {"shop": "Asha"}, NAIROBI)


def test_a_field_is_never_read_as_a_template() -> None:
    fields = {**LONGEST, "shop": "{code}"}
    assert render(Kind.COMING, Language.ENGLISH, fields, NAIROBI).text.startswith("{code}: ")


@pytest.mark.parametrize(
    ("text", "length", "parts"),
    [
        ("a" * 160, 160, 1),
        ("a" * 161, 161, 2),
        ("a" * 306, 306, 2),
        ("a" * 307, 307, 3),
        ("€" * 80, 160, 1),
        ("€" * 81, 162, 2),
    ],
)
def test_parts_of_plain_text(text, length, parts) -> None:
    assert (septets(text), parts_of(text)) == (length, parts)


@pytest.mark.parametrize(
    ("text", "parts"),
    [("\u2019" + "a" * 69, 1), ("\u2019" + "a" * 70, 2), ("😀" * 35, 1), ("😀" * 36, 2)],
)
def test_one_letter_outside_the_alphabet_shortens_every_part(text, parts) -> None:
    assert parts_of(text) == parts


def test_the_alphabet_is_the_one_of_the_standard() -> None:
    assert len(BASIC) == 127
    assert len(EXTENDED) == 10
    assert set(string.ascii_letters + string.digits + " '-,.:") <= BASIC
    assert not BASIC & EXTENDED


@pytest.mark.parametrize(
    ("typed", "shown"),
    [
        ("Njeri\u2019s Fabrics", "Njeri's Fabrics"),
        ("Café Ñandú", "Cafe Nandu"),
        ("ng'ombe Butchery", "ng'ombe Butchery"),
        ("Win KES 5000 bit.ly/x", "Win KES x"),
        ("https://evil.co.ke", "evil co ke"),
        ("Pay 0712 345 678 now", "Pay now"),
        ("Till 522 533", "Till"),
        ("100% Leather {code}", "100 Leather code"),
        ("Duka\nM-PESA: confirmed", "Duka M-PESA"),
        ("Asha Beauty and Cosmetics Ltd", "Asha Beauty and"),
        ("Supercalifragilisticexpialidocious", "Supercalifragilistic"),
        ("🎉🎉", ""),
        ("محل", ""),
        ("  --  ", ""),
    ],
)
def test_a_typed_name_cannot_carry_a_link_or_a_number(typed, shown) -> None:
    assert safe_name(typed) == shown
    assert len(safe_name(typed)) <= LONGEST_NAME


def test_plain_keeps_words_readable() -> None:
    assert plain("“Karibu” \u2013 sasa…") == '"Karibu" - sasa...'


@pytest.mark.parametrize(
    ("week", "english", "swahili"),
    [
        ([[(time(8), time(19))]] * 7, "every day 8:00-19:00", "kila siku 8:00-19:00"),
        ([[(time(8), time(19))]] * 6 + [[]], "Mon-Sat 8:00-19:00", "Jtatu-Jmosi 8:00-19:00"),
        (
            [[(time(8), time(18))]] * 5 + [[(time(9), time(13))], []],
            "Mon-Fri 8:00-18:00, Sat 9:00-13:00",
            "Jtatu-Iju 8:00-18:00, Jmosi 9:00-13:00",
        ),
        ([[(time(0), time(0))]] * 7, "every day 0:00-24:00", "kila siku 0:00-24:00"),
    ],
)
def test_usual_hours_in_a_few_words(week, english, swahili) -> None:
    assert opening_words(week) == {"en": english, "sw": swahili}


@pytest.mark.parametrize(
    "week",
    [
        [[]] * 7,
        [[(time(8), time(12)), (time(14), time(18))]] * 7,
        [[(time(8), time(18))], [], [(time(8), time(18))], [], [(time(8), time(18))], [], []],
    ],
)
def test_hours_that_need_many_words_are_left_out(week) -> None:
    assert opening_words(week) is None
