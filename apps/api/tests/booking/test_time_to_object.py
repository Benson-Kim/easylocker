"""A buyer has an hour to say that they refused nothing. It is an hour in which somebody answers
our phone, and it starts when they were told. Silence of somebody who was not told is no answer."""

import re
from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from devdb.identity import done, refusal

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.message import Refused
from app.features.parcels.wiring import parcel_jobs
from app.partners import PARCEL_PARTNERS

NAIROBI = ZoneInfo("Africa/Nairobi")
APPLIED = ("APPLIED", None)
OPENS, CLOSES = 8, 20


@pytest.fixture
def shop(trip, post):
    return Shop(trip, post)


class Shop:
    """The buyer said no at a counter. When, and when we hear of it, is up to each test."""

    def __init__(self, trip, post) -> None:
        self.trip, self.post = trip, post
        self.parcel = trip.at_point(trip.book())
        post.work()
        post.clear()

    def at(self, clock: str, days: int = 0) -> None:
        """The next time it is that late in Nairobi."""
        now = self.local()
        hour, minute = map(int, clock.split(":"))
        then = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        then += timedelta(days=days + (then < now))
        self.trip.clock.advance(then - now)

    def local(self) -> datetime:
        return self.trip.clock.now().astimezone(NAIROBI)

    def refuse(self) -> None:
        fields = {"parcel_id": self.parcel, "reason": "CHANGED_MIND"}
        self.trip.shop.device.record_unchecked("RECIPIENT_REFUSED", fields)
        assert self.trip.shop.sync()[-1] == APPLIED
        self.post.work()

    def text(self) -> str:
        [text] = [text for text in self.post.to("5678") if "refused parcel" in text]
        return text

    def promised(self) -> str:
        return re.search(r" by \w+ (\d+ \w+ \d\d:\d\d)", self.text()).group(1)

    def goes_back(self) -> bool:
        transactions = self.trip.market.service.kernel.transactions
        return bool(parcel_jobs(PARCEL_PARTNERS)[1].run(transactions, self.trip.clock))

    def in_doubt(self) -> bool:
        return done(self.seller().get(f"/parcels/{self.parcel}"))["refusal_in_doubt"]

    def seller(self):
        return self.trip.market.service.sign_in_again(self.trip.seller)

    def tasks(self):
        self.trip.sign_staff_in()
        path = f"/custody-exceptions?parcel_id={self.parcel}&kind=refusal_in_doubt"
        return [item["detail"] for item in done(self.trip.support().get(path))["items"]]


def test_an_hour_in_the_middle_of_the_day_is_an_hour(shop) -> None:
    shop.at("14:05")
    shop.refuse()
    shop.post.arrive()
    assert shop.promised().endswith("15:05")
    shop.at("15:04")
    assert not shop.goes_back()
    shop.at("15:05")
    assert shop.goes_back()


def test_what_is_left_in_the_evening_goes_on_in_the_morning(shop) -> None:
    shop.at("19:40")
    shop.refuse()
    shop.post.arrive()
    assert shop.promised().endswith("08:40")
    shop.at("20:40")
    assert not shop.goes_back()
    shop.at("08:39")
    assert not shop.goes_back()
    shop.at("08:40")
    assert shop.goes_back()


def test_at_night_nobody_is_woken_and_nothing_leaves_before_they_could_call(shop) -> None:
    shop.at("23:00")
    shop.refuse()
    assert shop.post.to("5678") == []
    shop.at("07:59")
    shop.post.work()
    assert (shop.post.to("5678"), shop.goes_back()) == ([], False)
    shop.at("08:00")
    assert not shop.goes_back()
    shop.post.work()
    shop.post.arrive()
    assert shop.promised().endswith("09:00")
    shop.at("08:59")
    assert not shop.goes_back()
    shop.at("09:00")
    assert shop.goes_back()


def test_support_answers_on_a_sunday_as_on_any_day(shop) -> None:
    days = (5 - shop.local().weekday()) % 7
    shop.at("19:30", days=days)
    assert shop.local().weekday() == 5
    shop.refuse()
    shop.post.arrive()
    assert shop.promised().endswith("08:30")
    shop.at("08:29")
    assert (shop.local().weekday(), shop.goes_back()) == (6, False)
    shop.at("08:30")
    assert shop.goes_back()


@pytest.mark.parametrize("opens", [7, 9])
def test_other_hours_of_support_are_kept(shop, opens) -> None:
    shop.trip.market.set("messages.support_opens_hour", opens)
    shop.at("19:30")
    shop.refuse()
    shop.post.arrive()
    assert shop.promised().endswith(f"0{opens}:30")


def test_a_message_that_reached_a_phone_late_starts_the_hour_then(shop) -> None:
    shop.at("10:00")
    shop.refuse()
    shop.at("10:50")
    shop.post.arrive()
    shop.at("11:49")
    assert not shop.goes_back()
    shop.at("11:50")
    assert shop.goes_back()


def test_a_message_that_did_not_arrive_is_no_yes(shop) -> None:
    shop.at("10:00")
    shop.refuse()
    for provider in (shop.post.one, shop.post.two):
        for message in provider.taken:
            shop.post.report(provider, message.reference, Failure.WRONG_NUMBER)
        shop.post.work()
    shop.at("12:00")
    assert not shop.goes_back()
    assert (shop.in_doubt(), shop.tasks()) == (True, ["NOT_TOLD"])
    shop.at("12:00", days=2)
    assert not shop.goes_back()


def test_a_message_nobody_reports_on_is_no_yes_either(shop) -> None:
    shop.at("10:00")
    shop.refuse()
    for _ in range(4):
        shop.post.after(hours=1)
        assert not shop.goes_back()
    assert shop.tasks() == ["NOT_TOLD"]


def test_while_no_sms_leaves_nothing_goes_back_and_a_person_calls(shop) -> None:
    for provider in (shop.post.one, shop.post.two):
        provider.always = Refused(Failure.UNREACHABLE)
    shop.at("10:00")
    shop.refuse()
    shop.at("10:59")
    assert not shop.goes_back()
    assert shop.tasks() == []
    shop.at("11:00")
    assert not shop.goes_back()
    assert shop.tasks() == ["NOT_TOLD"]


def test_without_a_number_to_call_the_message_names_the_page(shop) -> None:
    shop.trip.market.set("messages.support_phone", "", version=1)
    shop.at("10:00")
    shop.refuse()
    assert "Say so on its page by" in shop.text()


@pytest.fixture
def page(shop, buyer):
    """The buyer opened their parcel with its number and the last digits of their phone."""
    return buyer(shop.parcel).send


def test_a_buyer_denies_it_on_their_own_page(shop, page) -> None:
    assert refusal(page("POST", "/not-refused")) == (409, "not_refused")
    shop.at("10:00")
    shop.refuse()
    shop.post.arrive()
    seen = done(page("GET", "/parcel"))
    until = datetime.fromisoformat(seen["object_until"].replace("Z", "+00:00")).astimezone(NAIROBI)
    assert (f"{until:%H:%M}", seen["refusal_in_doubt"]) == ("11:00", False)

    shop.at("10:30")
    done(page("POST", "/not-refused"))
    shop.at("10:31")
    done(page("POST", "/not-refused"))

    seen = done(page("GET", "/parcel"))
    assert seen["refusal_in_doubt"] is True
    assert seen["object_until"] is None
    assert [step["kind"] for step in seen["steps"]][:2] == ["REFUSAL_DENIED", "REFUSED"]
    shop.at("12:00")
    assert not shop.goes_back()
    assert shop.tasks() == ["DENIED"]


def test_the_page_says_when_they_get_it_after_all(shop, page) -> None:
    shop.at("10:00")
    shop.refuse()
    done(page("POST", "/not-refused"))
    support = shop.trip.support()
    path = f"/custody-exceptions?parcel_id={shop.parcel}&kind=refusal_in_doubt"
    [task] = done(support.get(path))["items"]
    body = {"version": task["version"], "ruling": "resumed", "resolution": "Called the buyer"}
    done(support.send("POST", f"/custody-exceptions/{task['id']}/resolve", body))

    seen = done(page("GET", "/parcel"))
    assert (seen["status"], seen["refused_at"], seen["refusal_in_doubt"]) == (
        "AT_POINT",
        None,
        False,
    )
    assert seen["steps"][0]["kind"] == "WANTED_AFTER_ALL"


def test_nobody_denies_anything_without_an_open_visit(shop) -> None:
    shop.refuse()
    client = shop.trip.market.service.client
    answer = client.post("/my-parcel/not-refused", headers={"Idempotency-Key": uuid4().hex})
    assert answer.status_code in (401, 403)
    assert shop.tasks() == []
