"""Where is it, send my code again, I do not want it: from a basic phone."""

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from devdb.identity import done
from devdb.phone_menu import SWITCHES, PhoneMenu
from devdb.post import Post
from devdb.road import another_code

from app.features.messages.domain.wording import septets
from app.shared.limits import Limit
from app.shared.rate_limits import LocalRateLimiter

BUYER = "+254712345678"
WHERE, CODE, REFUSE = "Where is my parcel", "Send my code again", "I do not want it"
REFUSALS = "SELECT snapshot->>'proved_by' FROM audit_entry WHERE action LIKE 'parcel.refused%'"


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def menu(trip, post) -> PhoneMenu:
    for switch in SWITCHES:
        trip.market.set(switch, value=True)
    return PhoneMenu(trip.market.service)


@pytest.fixture
def phone(menu):
    return menu.phone(BUYER)


@pytest.fixture
def waiting(trip, post) -> str:
    """At the shop, and its recipient was sent the code a while ago."""
    parcel = trip.at_point(trip.book())
    post.arrive()
    trip.clock.advance(timedelta(minutes=10))
    return parcel


def choose(call, words: str) -> str:
    line = next(line for line in call.screen.splitlines() if words in line)
    shown = call.type(line.split()[0])
    assert septets(shown) <= 160
    return shown


def ask(line, words: str) -> str:
    return choose(line.dial(), words)


def ends(trip, parcel) -> str:
    return trip.road.parcel(parcel)["tracking_number"][-5:]


def codes(trip, parcel) -> list[str]:
    trip.road.work()
    return trip.road.inbox.codes(parcel, "handover")


def test_the_way_of_a_parcel_to_the_shop(trip, post, phone) -> None:
    parcel = trip.book()
    assert "The seller still has it" in ask(phone, WHERE)
    trip.at_hub(parcel)
    on_the_way = ask(phone, WHERE)
    assert f"Parcel {ends(trip, parcel)}\nIt is on its way.\nExpect it on" in on_the_way
    assert "Last news" in on_the_way
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()
    there = ask(phone, WHERE)
    assert "\nAt " in there
    assert "\nLast day " in there
    assert "\nOpen today " in there or "\nClosed until " in there


def test_nobody_reads_on_the_screen_what_is_in_it_or_what_it_costs(trip, post, phone) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="1500", contents="Blue dress"))
    shown = ask(phone, WHERE)
    assert "Pay the seller first" in shown
    assert "1500" not in shown.replace(",", "")
    assert "dress" not in shown
    trip.paid_by_word(parcel, trip.shop)
    assert "Seller must confirm your payment" in ask(phone, WHERE)


def test_a_shop_out_of_use_says_so_before_somebody_goes_there(trip, waiting, phone) -> None:
    engineer = trip.market.service.join(trip.market.admin, "maintenance")
    version = done(engineer.get(f"/locations/{trip.point}"))["version"]
    done(engineer.send("POST", f"/locations/{trip.point}/report-fault", {"version": version}))
    shown = ask(phone, WHERE)
    assert "It gives nothing out now" in shown
    assert "you lose no day" in shown
    assert "Last day" not in shown


def test_what_only_the_rider_says_is_not_certain_and_later_in_doubt(trip, post, phone) -> None:
    parcel = trip.at_hub(trip.book())
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.give(parcel, trip.shop.holder)
    trip.rider.sync()
    trip.road.work()
    assert "has not confirmed it yet" in ask(phone, WHERE)
    trip.clock.advance(timedelta(hours=25))
    trip.road.run_job("custody.alert_unconfirmed")
    assert "Do not go to the shop yet" in ask(phone, WHERE)


def test_what_was_handed_over_is_told_when_nothing_else_is_there(trip, waiting, phone) -> None:
    trip.shop.enter(waiting, codes(trip, waiting)[-1])
    trip.shop.sync()
    assert "Handed over on" in ask(phone, WHERE)
    trip.book()
    assert "The seller still has it" in ask(phone, WHERE)


def test_what_waits_is_on_the_list_however_many_came_after_it(trip, waiting, phone) -> None:
    for _ in range(5):
        trip.book()
    on_the_way = trip.at_hub(trip.book())
    listed = ask(phone, WHERE).splitlines()
    assert ends(trip, waiting) in listed[1]
    assert ends(trip, on_the_way) in listed[2]
    assert "Others: call us" in listed


def test_a_stranger_finds_nothing(waiting, menu) -> None:
    stranger = menu.phone("+254799000111")
    assert "No parcel is on its way" in ask(stranger, WHERE)
    assert "needs a code" in ask(stranger, CODE)
    assert "can be refused" in ask(stranger, REFUSE)


def test_from_reading_people_go_back_to_the_menu(waiting, phone) -> None:
    call = phone.dial()
    first = call.screen
    shown = choose(call, WHERE)
    assert call.type("7") == shown
    assert call.type("0") == first


def test_the_code_goes_by_sms_and_is_on_no_screen_and_in_no_log(
    trip, waiting, phone, query, caplog
) -> None:
    caplog.set_level(logging.DEBUG)
    [code] = codes(trip, waiting)
    caplog.clear()
    call = phone.dial()
    shown = choose(call, CODE)
    assert f"parcel {ends(trip, waiting)} goes to this phone by SMS" in shown
    assert not call.goes_on
    kept = query("SELECT coalesce(answer, '') || facts::text || heard FROM ussd_session")
    assert code not in shown + "".join(text for [text] in kept)
    assert code not in caplog.text
    assert BUYER[-9:] not in caplog.text
    assert codes(trip, waiting) == [code, code]


def test_repeats_and_calls_at_once_send_one(trip, waiting, menu) -> None:
    calls = [menu.phone(BUYER).dial() for _ in range(5)]
    with ThreadPoolExecutor(5) as pool:
        shown = set(pool.map(lambda call: choose(call, CODE), calls))
    assert len(shown) == 1
    assert calls[0].send() in shown
    assert len(codes(trip, waiting)) == 2


def test_the_web_and_the_menu_are_one_count(trip, waiting, limits, buyer) -> None:
    service = trip.market.service
    counted = PhoneMenu(service, limiter=service.app.state.rate_limiter).phone(BUYER)
    opened = buyer(waiting)
    done(opened.send("POST", "/code", {}))
    for _ in range(2):
        trip.clock.advance(timedelta(minutes=3))
        assert "goes to this phone by SMS" in ask(counted, CODE)
    trip.clock.advance(timedelta(minutes=3))
    assert "as often as we can" in ask(counted, CODE)
    assert opened.send("POST", "/code", {}).status_code == 429
    assert len(codes(trip, waiting)) == 4


def test_a_locked_code_needs_a_person(trip, waiting, phone) -> None:
    [right] = codes(trip, waiting)
    for _ in range(5):
        trip.shop.enter(waiting, another_code(right))
    trip.shop.sync()
    trip.road.work()
    assert "This code is locked" in ask(phone, CODE)
    assert "The code is locked" in ask(phone, WHERE)
    assert codes(trip, waiting) == [right]


def test_a_code_before_the_parcel_is_there_is_promised(trip, post, phone) -> None:
    parcel = trip.book()
    assert "when the parcel is there" in ask(phone, CODE)
    trip.at_hub(parcel)
    assert "when the parcel is there" in ask(phone, CODE)
    assert codes(trip, parcel) == []


def test_who_has_one_parcel_waiting_is_not_asked_which(trip, waiting, phone) -> None:
    trip.book()
    assert f"parcel {ends(trip, waiting)} goes" in ask(phone, CODE)


def test_refusing_before_it_leaves_cancels_it(trip, post, phone, query) -> None:
    parcel = trip.book()
    post.clear()
    call = phone.dial()
    question = choose(call, REFUSE)
    assert "The seller will not send it." in question
    assert "This cannot be undone." in question
    assert trip.road.status(parcel) == "READY"
    said = choose(call, "I did not order it")
    assert "is cancelled and will not be sent" in said
    assert call.send() == said
    post.work()
    assert trip.road.status(parcel) == "CANCELLED"
    assert query(REFUSALS) == [("own_phone",)]
    [told] = post.to(BUYER)
    assert "you refused parcel" in told
    assert "You refused it, so it was not sent" in ask(phone, WHERE)


def test_refusing_at_the_shop_sends_it_back(trip, post, waiting, phone, query) -> None:
    call = phone.dial()
    question = choose(call, REFUSE)
    assert "It goes back to the seller." in question
    assert "This cannot be undone." in question
    assert "goes back to the seller" in choose(call, "I changed my mind")
    post.work()
    assert trip.road.parcel(waiting)["refusal_reason"] == "CHANGED_MIND"
    assert query(REFUSALS) == [("own_phone",)]
    assert "do not want this parcel" in ask(phone, WHERE)
    assert "No parcel for this phone can be refused" in ask(phone, REFUSE)


def test_calls_that_refuse_at_once_are_one_refusal(trip, post, waiting, menu, query) -> None:
    calls = [menu.phone(BUYER).dial() for _ in range(4)]
    for call in calls:
        choose(call, REFUSE)
    with ThreadPoolExecutor(4) as pool:
        said = list(pool.map(lambda call: call.type("1"), calls))
    assert query(REFUSALS) == [("own_phone",)]
    assert all("goes back to the seller" in text for text in said)


def test_on_the_road_the_screen_says_where_to_refuse(trip, post, phone, query) -> None:
    parcel = trip.book()
    call = phone.dial()
    choose(call, REFUSE)
    trip.at_hub(parcel)
    assert "it has changed" in call.type("1")
    assert "When it is at the shop you can refuse it" in ask(phone, REFUSE)
    assert trip.road.status(parcel) == "AT_HUB"
    assert query(REFUSALS) == []


def test_a_phone_that_was_corrected_in_the_middle_refuses_nothing(
    trip, waiting, phone, database, query
) -> None:
    call = phone.dial()
    choose(call, REFUSE)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE parcel SET recipient_phone = '+254799000111'")
    assert "already" in call.type("1")
    assert query(REFUSALS) == []
    assert trip.road.status(waiting) == "AT_POINT"


@pytest.mark.parametrize("typed", ["", "3", "yes", "0001"])
def test_what_is_no_answer_refuses_nothing(waiting, phone, query, typed) -> None:
    call = phone.dial()
    question = choose(call, REFUSE)
    assert call.type(typed) == question
    assert query(REFUSALS) == []


STAFF_TOLD = "SELECT count(*) FROM outbox WHERE payload->>'notice' = 'phone_menu_unusual'"


def test_until_it_is_switched_on_nothing_that_is_final_is_done_here(
    trip, waiting, menu, query
) -> None:
    call = menu.phone(BUYER).dial()
    choose(call, REFUSE)
    trip.market.set(SWITCHES[0], value=False, version=1)
    assert "You cannot refuse a parcel in this menu yet" in call.type("1")
    assert "You cannot refuse a parcel in this menu yet" in ask(menu.phone(BUYER), REFUSE)
    assert query(REFUSALS) == []
    assert trip.road.status(waiting) == "AT_POINT"


def test_one_person_switches_it_off_and_two_switch_it_on(trip) -> None:
    person = trip.market.operations
    for switch in SWITCHES:
        [shown] = [
            item for item in done(person.get("/settings"))["items"] if item["name"] == switch
        ]
        assert (shown["value"], shown["needs_two_people"]) == (False, True)
        alone = person.send("PUT", f"/settings/{switch}", {"version": 0, "value": True})
        assert alone.json()["error"]["code"] == "second_person_needed"
        trip.market.set(switch, value=True)
        done(person.send("PUT", f"/settings/{switch}", {"version": 1, "value": False}))


def test_staff_hear_once_an_hour_of_very_many_answers_and_calls(
    trip, waiting, menu, query, monkeypatch
) -> None:
    limits = LocalRateLimiter(trip.clock)
    counted = PhoneMenu(trip.market.service, limiter=limits)
    monkeypatch.setattr("ussd_gateway.turn.MANY_ANSWERS", Limit("a", 1, timedelta(hours=1)))
    another = trip.book()
    call = counted.phone(BUYER).dial()
    choose(call, REFUSE)
    choose(call, ends(trip, another))
    call.type("1")
    assert query(STAFF_TOLD) == [(0,)]
    call = counted.phone(BUYER).dial()
    choose(call, REFUSE)
    call.type("1")
    [[told]] = query(STAFF_TOLD)
    assert told > 0
    monkeypatch.setattr("ussd_gateway.conversation.MANY_CALLS", Limit("c", 3, timedelta(hours=1)))
    for n in range(6):
        assert "EasyLocker" in counted.phone(f"+25471100000{n}").dial().screen
    assert query(STAFF_TOLD) == [(told,)]
    trip.clock.advance(timedelta(minutes=61))
    for n in range(6):
        counted.phone(f"+25471100000{n}").dial()
    assert query(STAFF_TOLD) == [(told * 2,)]
