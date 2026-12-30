import re
import string
from dataclasses import replace
from datetime import date, datetime, time, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.features.cases.wiring import Trouble
from app.features.messages.domain.kinds import (
    CODES,
    COLLECTION_CODES,
    FOR_THE_RECIPIENT,
    Kind,
    Language,
    Wish,
)
from app.features.messages.domain.numbers import ParcelNumber
from app.features.messages.domain.opening_words import opening_words
from app.features.messages.domain.templates import TEMPLATES, WISHES, MissingField, render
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
from app.partners.cases import PROBLEMS
from app.partners.messages import NOBODY_NAMED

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
    "wish": WISHES[Wish.OTHER_COLLECTOR],
    "at": datetime(2027, 1, 30, 15, 30, tzinfo=timezone.utc),
    "collector": "Mary Wanjiku wa Kamau-Ot",
    "another": None,
    "unnamed": None,
    "goods": {"en": "food supplements", "sw": "bidhaa za usafi"},
    "report": "MMMM NNNN",
    "problem": PROBLEMS[Trouble.SELLER_IS_SILENT],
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


WAYS_TO_OBJECT = ["call", "call_by", "call_now", "page", "page_by", "page_now"]


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("way", WAYS_TO_OBJECT)
def test_how_to_object_to_a_refusal_is_never_left_out(way, language) -> None:
    said = {**LONGEST, way: LONGEST["until"] if way.endswith("_by") else "yes"}
    said["parcel"] = "4829 1507 44156"
    text = render(Kind.REFUSED, language, said, NAIROBI).text
    assert parts_of(text) == 1, (len(text), text)
    assert LONGEST["help"] in text or ("page" in text or "ukurasa" in text)
    assert way.startswith("page") or LONGEST["help"] in text
    assert ("18:30" in text) == way.endswith("_by")


@pytest.mark.parametrize("language", list(Language))
def test_a_seller_is_told_no_more_than_we_know(language) -> None:
    text = render(Kind.REFUSED_BY_BUYER, language, {**LONGEST, "doubt": "yes"}, NAIROBI).text
    assert parts_of(text) == 1
    assert "back" not in text
    assert "kinarudi" not in text.lower()


NUMBERS = [
    ParcelNumber(uuid4(), digits)
    for digits in ("4829150744156", "7730218890215", "1029384777340", "5566778812345")
]
NEW = [replace(number, is_new=True) for number in NUMBERS]
WHOLE = "4829 1507 44156"
NO_LINKS = {Language.ENGLISH: "never send payment links", Language.SWAHILI: "Hatutumi link"}
TO_THE_BUYER = sorted(FOR_THE_RECIPIENT)
CROWDED = {
    (Kind.PAYMENT_WAITS, Language.ENGLISH),
    (Kind.MONEY_TO_COME_BACK, Language.ENGLISH),
    (Kind.PHONE_CHECK, Language.ENGLISH),
    (Kind.PHONE_CHECK, Language.SWAHILI),
    (Kind.MORE_TIME, Language.ENGLISH),
    (Kind.MORE_TIME, Language.SWAHILI),
    (Kind.CODE_REPLACED, Language.ENGLISH),
    (Kind.CODE_REPLACED, Language.SWAHILI),
    (Kind.PLACE_OUT, Language.ENGLISH),
    (Kind.PLACE_OUT, Language.SWAHILI),
}
"""With the longest names there is no room to say that we never send payment links."""


@pytest.mark.parametrize("numbers", [NUMBERS[:1], NEW[:1]])
@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("kind", sorted(FOR_THE_RECIPIENT))
def test_a_parcel_without_names_says_that_it_was_ordered_and_from_us(
    kind, language, numbers
) -> None:
    """Whoever reads it over a shoulder learns nothing, and the buyer that it is no trick."""
    fields = {**LONGEST, **NOBODY_NAMED, "count": None}
    text = render(kind, language, fields, NAIROBI, numbers).text
    assert text.startswith("EasyLocker: ")
    assert {"en": "you ordered", "sw": "ulichoagiza"}[language.value] in text
    assert parts_of(text) == 1, (len(text), text)
    for hidden in ("Fashion", "food", "bidhaa", "None", "  ", "you ordered for you"):
        assert hidden not in text


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("kind", TO_THE_BUYER)
def test_whichever_text_is_the_first_holds_the_whole_number(kind, language) -> None:
    first = render(kind, language, {**LONGEST, "count": None}, NAIROBI, NEW[:1])
    assert parts_of(first.text) == 1, (len(first.text), first.text)
    assert WHOLE in first.text
    assert first.given_whole == (NEW[0].parcel_id,)
    assert (NO_LINKS[language] in first.text) is ((kind, language) not in CROWDED)
    assert first.text.count(NO_LINKS[language]) <= 1


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("kind", TO_THE_BUYER)
def test_the_next_text_says_it_when_the_first_had_no_room(kind, language) -> None:
    unwarned = [replace(NUMBERS[0], is_warned=False)]
    crowded = render(kind, language, {**LONGEST, "count": None}, NAIROBI, unwarned)
    assert crowded.warned == ([NUMBERS[0].parcel_id] if NO_LINKS[language] in crowded.text else [])
    usual = {**LONGEST, "count": None, "shop": "Asha", "place": "Duka Moja", "amount": "KES 500"}
    text = render(kind, language, usual, NAIROBI, unwarned).text
    assert parts_of(text) == 1
    has_room = (kind, language) != (Kind.PHONE_CHECK, Language.ENGLISH)
    assert (NO_LINKS[language] in text) is has_room


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("kind", TO_THE_BUYER)
def test_later_texts_are_short_but_the_code_brings_the_whole_number_again(kind, language) -> None:
    later = render(kind, language, {**LONGEST, "count": None}, NAIROBI, NUMBERS[:1])
    assert parts_of(later.text) == 1
    assert (WHOLE in later.text) is (kind in COLLECTION_CODES)
    assert "44156" in later.text


@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("kind", sorted(set(Kind) - FOR_THE_RECIPIENT))
def test_sellers_and_riders_get_the_short_number(kind, language) -> None:
    assert WHOLE not in render(kind, language, LONGEST, NAIROBI, NUMBERS[:1]).text


@pytest.mark.parametrize("language", list(Language))
def test_the_code_at_the_shop_keeps_what_matters_with_the_longest_names(language) -> None:
    text = render(Kind.CODE_AT_SHOP, language, LONGEST, NAIROBI, NEW[:1]).text
    for needed in (WHOLE, "Mama Njeri Supermarket A", "18:30", "482916", NO_LINKS[language]):
        assert needed in text


@pytest.mark.parametrize("language", list(Language))
def test_a_new_code_names_the_place_and_the_last_day_with_the_longest_names(language) -> None:
    text = render(Kind.CODE_REPLACED, language, LONGEST, NAIROBI, NUMBERS[:1]).text
    for needed in (WHOLE, "Mama Njeri Supermarket A", "18:30", "482916"):
        assert needed in text


@pytest.mark.parametrize("language", list(Language))
def test_several_late_parcels_get_as_many_whole_numbers_as_fit(language) -> None:
    late = {**LONGEST, "count": 4}
    first = render(Kind.LATE, language, late, NAIROBI, NEW)
    assert parts_of(first.text) == 1
    given = [number for number in NEW if number.whole in first.text]
    assert given
    assert [number.parcel_id for number in given] == list(first.given_whole)

    one_is_new = [NUMBERS[0], NEW[1], *NUMBERS[2:]]
    assert (
        "7730 2188 90215, 44156, 77340 +1"
        in render(Kind.LATE, language, late, NAIROBI, one_is_new).text
    )


BECOMES_A_LINK = re.compile(r"(?i)://|www|@|\w\.[a-z]|\w/\w")
"""Phones make a link of any two words with a dot between them, also without http."""
TYPED = ["https://duka.co.ke", "duka.co.ke", "www.duka.shop", "bit.ly/x1", "a@b.ke", "Duka.Kali"]


@pytest.mark.parametrize("typed", TYPED)
def test_no_text_holds_anything_that_a_phone_turns_into_a_link(typed) -> None:
    names = {name: safe_name(typed) or None for name in ("shop", "place", "landmark")}
    for kind, language in EVERY:
        for fields in (LONGEST, {**LONGEST, **names, "shop": names["shop"] or "Duka"}):
            for numbers in ((), NUMBERS[:1], NEW[:1], NEW):
                told = {**fields, "count": len(numbers) if len(numbers) > 1 else None}
                for road in (None, "yes"):
                    text = render(kind, language, {**told, "on_the_road": road}, NAIROBI, numbers)
                    assert not BECOMES_A_LINK.search(text.text), text.text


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


CHECKS = [(wish, language) for wish in Wish for language in Language]


@pytest.mark.parametrize("numbers", [NEW[:1], NUMBERS[:1]])
@pytest.mark.parametrize(("wish", "language"), CHECKS)
def test_the_code_that_proves_a_phone_cannot_be_taken_for_the_one_to_collect(
    wish, language, numbers
) -> None:
    fields = {**LONGEST, "wish": WISHES[wish]}
    text = render(Kind.PHONE_CHECK, language, fields, NAIROBI, numbers).text
    collect = render(Kind.CODE_AT_SHOP, language, LONGEST, NAIROBI, numbers).text
    code_word, not_to_collect, never_call = {
        Language.ENGLISH: ("Code", "not the code to collect", "We never call to ask for it"),
        Language.SWAHILI: ("Msimbo", "Si msimbo wa kuchukua", "Hatupigi simu kuiuliza"),
    }[language]
    assert parts_of(text) == 1, (len(text), text)
    assert not_to_collect in text
    assert never_call in text
    assert WISHES[wish][language.value] in text
    assert f"{code_word} 482916" in collect
    assert f"{code_word} 482916".lower() not in text.lower()
    assert "Mama Njeri" not in text
    assert NO_LINKS[language] not in text or numbers[0].is_new


def test_the_code_that_proves_a_phone_with_usual_names() -> None:
    usual = {**LONGEST, "shop": "Njeri Fabrics", "wish": WISHES[Wish.REFUSE]}
    assert render(Kind.PHONE_CHECK, Language.ENGLISH, usual, NAIROBI, NUMBERS[:1]).text == (
        "Njeri Fabrics: type 482916 on our page to refuse parcel 44156."
        " It is not the code to collect. We never call to ask for it. You did not ask? Do nothing."
    )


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
