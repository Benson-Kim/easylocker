"""What the screen says of a parcel that waits, with the longest names and the most to say."""

from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest

from app.features.buyers.domain.story import Step
from app.features.buyers.domain.waiting import Place, PlaceDay, Wait
from app.features.buyers.ports import SeenParcel
from app.features.buyers.queries import ParcelPage
from app.features.messages.domain.wording import is_gsm, septets
from app.features.phone_menu.wiring import MenuSession
from easylocker_rules.custody import ParcelState
from ussd_gateway.flows.where_is_it import lines_of
from ussd_gateway.turn import Turn
from ussd_gateway.words import LONGEST_SCREEN, screen

NOON = datetime(2026, 9, 30, 9, tzinfo=timezone.utc)
DAY = [(time(8), time(13)), (time(14), time(18, 30))]
PLACE = Place(
    name="Wanjiku & Sons Fashion House Embakasi",
    area="Embakasi East Estate",
    landmark=None,
    days=[PlaceDay(date(2026, 9, 30) + timedelta(days=n), DAY, is_unusual=False) for n in range(8)],
    gives_out=True,
    out_since=None,
    last_heard_at=NOON - timedelta(days=1),
    is_silent=True,
)


def page(status: ParcelState = "AT_POINT", place: Place | None = PLACE, **changes) -> ParcelPage:
    parcel = SeenParcel(
        number="EL2600044156",
        seller="Mama Mboga",
        contents="Blue dress",
        status=status,
        goes_back=False,
        is_in_doubt=False,
        is_code_locked=True,
        place=place,
        door=None,
        amount=Decimal(1500),
        currency="KES",
        payment="said_paid",
        sealed_goods=None,
        deadline=NOON,
        time_stands_still_since=None,
        expected_on=date(2026, 9, 30),
        is_late=True,
        refusal_reason=None,
        news=[],
        has_earlier_news=False,
    )
    return ParcelPage(
        parcel=replace(parcel, **changes),
        wait=Wait(NOON + timedelta(days=7), None),
        accepted_at=None,
        missed=None,
        refusal=None,
        refused_early_at=None,
        steps=[Step("AT_POINT", NOON, None, is_confirmed=False)],
    )


def shown(known: ParcelPage, language: str = "en", now: datetime = NOON) -> str:
    session = MenuSession.open("africastalking", "r" * 20, "+254700000001", language, "", now)
    turn = Turn(None, session, None)  # type: ignore[arg-type]
    name = turn.say("where.parcel", number="44156")
    return screen((name, *lines_of(turn, known, now), turn.say("back")))


CLOSED_NOW = replace(PLACE, days=[replace(PLACE.days[0], hours=[]), *PLACE.days[1:]])
OUT_OF_USE = replace(PLACE, gives_out=False, out_since=NOON)


@pytest.mark.parametrize("language", ["en", "sw"])
@pytest.mark.parametrize("payment", ["nothing", "to_pay", "said_paid", "settled"])
@pytest.mark.parametrize("place", [PLACE, CLOSED_NOW, OUT_OF_USE])
@pytest.mark.parametrize("until", [None, NOON + timedelta(days=7)])
def test_the_place_the_hours_the_day_and_the_payment_always_fit(
    language, payment, place, until
) -> None:
    known = replace(page(place=place, payment=payment), wait=Wait(until, 3))
    text = shown(known, language)
    assert septets(text) <= LONGEST_SCREEN
    assert is_gsm(text)


@pytest.mark.parametrize("language", ["en", "sw"])
def test_a_name_in_another_script_does_not_make_the_screen_unreadable(language) -> None:
    text = shown(page(place=replace(PLACE, name="Дом 🏪", area="Кибера")), language)
    assert is_gsm(text)
    assert ("a shop, call us" in text) or ("dukani, tupigie" in text)


@pytest.mark.parametrize(
    ("at", "says"),
    [
        (time(6), "Open today 08:00-13:00, 14:00-18:30"),
        (time(12), "Open today 08:00-13:00, 14:00-18:30"),
        (time(18, 29), "Open today"),
        (time(18, 30), "Closed until Thu 1 Oct 08:00"),
        (time(23, 59), "Closed until Thu 1 Oct 08:00"),
    ],
)
def test_the_hours_are_those_somebody_can_still_use(at, says) -> None:
    now = datetime.combine(date(2026, 9, 30), at, timezone(timedelta(hours=3)))
    assert says in shown(page(), now=now)


def test_a_place_that_never_opens_is_closed() -> None:
    never = replace(PLACE, days=[replace(day, hours=[]) for day in PLACE.days])
    assert "Closed now. Call us" in shown(page(place=never))


@pytest.mark.parametrize("status", ParcelState.__args__)
def test_each_state_has_something_to_say(status) -> None:
    text = shown(page(status), "sw")
    assert len(text.splitlines()) >= 3
    assert septets(text) <= LONGEST_SCREEN


def test_a_shop_that_takes_no_word_for_it_comes_before_an_old_sign_of_life() -> None:
    known = page(payment="nothing", is_code_locked=False)
    assert "has not confirmed it yet" in shown(known)
    confirmed = replace(known, steps=[replace(known.steps[0], is_confirmed=True)])
    assert "No news from there since Tue 29 Sep 12:00" in shown(confirmed)
