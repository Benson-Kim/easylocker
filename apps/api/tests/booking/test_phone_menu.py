"""The menu of a basic phone. The network says who calls, repeats what it likes and loses the
rest."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from devdb.identity import done
from devdb.phone_menu import PATH, SECRET, SWITCHES, PhoneMenu
from devdb.post import Post
from devdb.written import logged, without_random

from app.features.messages.domain.wording import septets
from app.features.phone_menu.wiring import FORGET_MENU_SESSIONS
from app.shared.rate_limits import LocalRateLimiter

BUYER = "+254712345678"
CLAIM = "SELECT status, confirmed_by_kind FROM cod_record ORDER BY created_at"
CALLS = "SELECT count(*), count(*) FILTER (WHERE committed) FROM ussd_session"


@pytest.fixture
def menu(counter) -> PhoneMenu:
    for switch in SWITCHES:
        counter.market.set(switch, value=True)
    return PhoneMenu(counter.market.service)


@pytest.fixture
def seller(counter, menu):
    return menu.phone(counter.seller.phone)


def claimed(counter, amount: str = "500") -> str:
    parcel = counter.waiting(amount)
    assert counter.send(counter.claiming(parcel)) == [("APPLIED", None)]
    return parcel


def number(query, parcel: str) -> str:
    [(found,)] = query(f"SELECT tracking_number FROM parcel WHERE id = '{parcel}'")  # noqa: S608
    return found


def item(call, words: str) -> str:
    """The digit in front of these words."""
    return next(line.split()[0] for line in call.screen.splitlines() if words in line)


def test_the_first_screen_says_nothing_about_anybody(counter, menu, query) -> None:
    parcel = claimed(counter)
    screen = menu.phone(BUYER).dial().screen
    assert screen.splitlines()[0] == "EasyLocker"
    assert number(query, parcel)[-5:] not in screen
    assert "paid" not in screen
    assert septets(screen) <= 160


def test_a_seller_says_in_three_steps_that_the_money_came(counter, seller, query) -> None:
    parcel = claimed(counter)
    call = seller.dial()
    question = call.type(item(call, "says they paid"))
    assert number(query, parcel)[-5:] in question
    assert "KES 500" in question
    assert "ending 01" in question
    assert "own M-Pesa" in question
    said = call.type("1")
    assert "has come" in said
    assert not call.goes_on
    assert query(CLAIM) == [("CONFIRMED", "seller_ussd")]
    assert counter.payment(parcel)["confirmed_by"] is not None


def test_repeated_final_step_single_effect(counter, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    call.type_without_answer("1")
    first = call.send()
    assert call.send() == first
    assert "has come" in first
    assert query(CLAIM) == [("CONFIRMED", "seller_ussd")]
    assert query("SELECT count(*) FROM audit_entry WHERE action LIKE '%confirmed'") == [(1,)]
    assert query(CALLS) == [(1, 1)]


def test_the_same_final_step_five_times_at_once_is_one_answer(counter, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    call.typed.append("1")
    with ThreadPoolExecutor(5) as pool:
        answers = {pool.submit(call.post, call.fields()) for _ in range(5)}
        assert len({answer.result() for answer in answers}) == 1
    assert query("SELECT count(*) FROM audit_entry WHERE action LIKE '%confirmed'") == [(1,)]


@pytest.mark.parametrize("steps", [0, 1])
def test_a_call_that_drops_before_the_end_changed_nothing(counter, seller, query, steps) -> None:
    claimed(counter)
    dropped = seller.dial()
    for _ in range(steps):
        dropped.type(item(dropped, "says they paid"))
    assert query(CLAIM) == [("CLAIMED_PAID", None)]
    again = seller.dial()
    again.type(item(again, "says they paid"))
    again.type("1")
    assert query(CLAIM) == [("CONFIRMED", "seller_ussd")]


def test_two_calls_at_once_answer_once_and_the_other_is_told(counter, seller, query) -> None:
    claimed(counter)
    one, two = seller.dial(), seller.dial()
    for call in (one, two):
        call.type(item(call, "says they paid"))
    assert "has come" in one.type("1")
    assert "already" in two.type("2")
    assert not two.goes_on
    assert query(CLAIM) == [("CONFIRMED", "seller_ussd")]


def test_steps_out_of_order_choose_nothing(counter, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    paid = item(call, "says they paid")
    question = call.type(paid)
    call.typed = [paid, "1", "1"]
    assert call.send() == question
    call.typed = []
    assert call.send() == question
    assert query(CLAIM) == [("CLAIMED_PAID", None)]


def test_a_page_that_dials_for_somebody_answers_nothing(counter, seller, query) -> None:
    """A link can hold *384*1234*2*1#, and one tap would send all of it."""
    claimed(counter)
    paid = item(seller.dial(), "says they paid")
    call = seller.dial(f"{paid}*1")
    assert call.screen.startswith("EasyLocker\n")
    assert query(CLAIM) == [("CLAIMED_PAID", None)]
    assert "KES 500" in call.type(paid)


def test_the_answer_no_goes_to_the_buyer_like_any_other(counter, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    assert "has not come" in call.type("2")
    assert query(CLAIM) == [("DISPUTED", None)]


def test_several_payments_are_listed_the_longest_wait_first(counter, seller, query) -> None:
    first = claimed(counter, "500")
    counter.clock.advance(timedelta(minutes=1))
    second = claimed(counter, "700")
    call = seller.dial()
    listed = call.type(item(call, "says they paid")).splitlines()
    assert listed[1] == f"1 {number(query, first)[-5:]} KES 500"
    assert listed[2] == f"2 {number(query, second)[-5:]} KES 700"
    assert "KES 700" in call.type("2")
    assert call.type("0").startswith("EasyLocker\n")
    call.type(item(call, "says they paid"))
    call.type("2")
    call.type("1")
    assert counter.payment(second)["status"] == "CONFIRMED"
    assert counter.payment(first)["status"] == "CLAIMED_PAID"


@pytest.mark.parametrize("typed", ["9", "", "a", "1.0", "-1", "٣", "1 OR 1", "99999999999"])
def test_what_is_no_choice_asks_again(counter, seller, query, typed) -> None:
    claimed(counter)
    call = seller.dial()
    question = call.type(item(call, "says they paid"))
    assert call.type(typed) == question
    assert call.goes_on
    assert query(CLAIM) == [("CLAIMED_PAID", None)]
    assert "has come" in call.type("1")


def test_only_the_sellers_own_people_see_or_answer(counter, menu, query) -> None:
    claimed(counter)
    other = counter.market.seller("Another Shop")
    operations = counter.market.operations
    for phone in (BUYER, "+254799000111", operations.phone):
        assert "paid" not in menu.phone(phone).dial().screen
    call = menu.phone(other.phone).dial()
    assert "No buyer says" in call.type(item(call, "says they paid"))
    assert query(CLAIM) == [("CLAIMED_PAID", None)]


def test_a_role_that_ends_in_the_middle_of_a_call_answers_nothing(counter, menu, query) -> None:
    clerk = counter.market.service.join(counter.seller, "seller_staff")
    claimed(counter)
    call = menu.phone(clerk.phone).dial()
    call.type(item(call, "says they paid"))
    query(
        "UPDATE organisation_member SET status = 'removed' WHERE role_id ="
        " (SELECT id FROM role WHERE key = 'seller_staff') RETURNING id"
    )
    assert "already" in call.type("1")
    assert query(CLAIM) == [("CLAIMED_PAID", None)]


def test_a_call_belongs_to_the_phone_that_began_it(counter, menu, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    stolen = {**call.fields(), "phoneNumber": BUYER, "text": f"{call.typed[0]}*1"}
    assert menu.post(stolen).startswith("END ")
    assert query(CLAIM) == [("CLAIMED_PAID", None)]


def test_a_call_that_took_too_long_ends(counter, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    counter.clock.advance(timedelta(minutes=5))
    assert "too long" in call.type("1")
    assert query(CLAIM) == [("CLAIMED_PAID", None)]


def test_everybody_who_answers_for_the_seller_hears_what_the_menu_did(counter, seller) -> None:
    clerk = counter.market.service.join(counter.seller, "seller_staff")
    claimed(counter)
    post = Post(counter.market.service)
    post.work()
    post.clear()
    call = seller.dial()
    call.type(item(call, "says they paid"))
    call.type("1")
    post.work()
    for person in (counter.seller, clerk):
        [text] = [text for text in post.to(person.phone[-9:]) if "by phone menu" in text]
        assert "KES 500" in text
        assert "has come" in text


def test_swahili_stays_also_for_the_next_call_and_the_messages(menu, query) -> None:
    phone = menu.phone(BUYER)
    call = phone.dial()
    assert "Je, SMS hii" in call.type(item(call, "Kiswahili"))
    assert "Je, SMS hii" in phone.dial().screen
    assert query("SELECT language FROM message_preference") == [("sw",)]
    again = phone.dial()
    assert "Is this SMS real?" in again.type(item(again, "English"))


def test_is_this_sms_real_names_when_and_what_sort_and_never_what_it_said(trip, query) -> None:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    parcel = trip.at_hub(trip.book())
    menu = PhoneMenu(trip.market.service)
    call = menu.phone(BUYER).dial()
    said = call.type(item(call, "real"))
    assert "We sent this phone" in said
    assert "parcel news" in said
    assert "never ask for a PIN" in said
    assert number(query, parcel)[-5:] not in said
    assert "Mama" not in said

    stranger = menu.phone("+254799000111").dial()
    assert "sent nothing to this phone" in stranger.type(item(stranger, "real"))


def test_a_corrected_phone_hears_only_of_its_own_messages(trip) -> None:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    parcel = trip.at_hub(trip.book())
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(parcel, "0799 040 111")
    menu = PhoneMenu(trip.market.service)
    for phone in ("+254799040111", BUYER):
        call = menu.phone(phone).dial()
        assert "sent nothing" in call.type(item(call, "real"))


def test_nobody_calls_in_the_name_of_a_phone_without_the_secret(counter, seller, query) -> None:
    claimed(counter)
    call = seller.dial()
    menu = PhoneMenu(counter.market.service)
    answers = [
        menu.client.post(path, data=call.fields())
        for path in (
            PATH[:-1] + "x",
            "/ussd/africastalking/" + "x" * 40,
            f"/ussd/another/{SECRET}",
            "/ussd/africastalking/é",
        )
    ]
    assert {answer.status_code for answer in answers} == {404}
    assert menu.client.get(PATH).status_code == 405
    elsewhere = PhoneMenu(counter.market.service, address="203.0.113.9", ussd_from="10.0.0.0/8")
    assert elsewhere.client.post(PATH, data=call.fields()).status_code == 404
    inside = PhoneMenu(counter.market.service, address="10.1.2.3", ussd_from="10.0.0.0/8")
    assert inside.client.post(PATH, data=call.fields()).status_code == 200


def test_floods_stop_at_the_phone_and_at_the_stranger(counter) -> None:
    limiter = LocalRateLimiter(counter.clock)
    menu = PhoneMenu(counter.market.service, limiter)
    call = menu.phone(BUYER).dial()
    for _ in range(100):
        call.send()
    assert "Too many calls" in call.screen
    assert "EasyLocker" in menu.phone("+254799000111").dial().screen
    wrong = "/ussd/africastalking/" + "x" * 40
    codes = [menu.client.post(wrong, data=call.fields()).status_code for _ in range(70)]
    assert (codes[0], codes[-1]) == (404, 429)


def test_a_fault_of_ours_ends_the_call_with_something_to_quote(
    counter, seller, monkeypatch, query
) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))

    def broken(*args, **more):
        raise RuntimeError("the disk is full")

    monkeypatch.setattr("ussd_gateway.flows.buyer_paid.tell_answered_by_menu", broken)
    screen = call.type("1")
    assert "Reference" in screen
    assert "disk" not in screen
    assert not call.goes_on
    assert query(CLAIM) == [("CLAIMED_PAID", None)]


def test_no_phone_no_amount_and_nothing_typed_reaches_the_log(counter, seller, caplog) -> None:
    caplog.set_level("DEBUG")
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    call.type("73519")
    call.type("1")
    written = without_random(logged(caplog.records))
    assert "ussd.step" in written
    for secret in (counter.seller.phone[1:], counter.seller.phone[-6:], "73519", SECRET, "500.00"):
        assert secret not in written


def test_calls_are_forgotten_after_three_days(counter, menu, query) -> None:
    menu.phone(BUYER).dial()
    service = counter.market.service
    counter.clock.advance(timedelta(days=2))
    assert FORGET_MENU_SESSIONS.run(service.kernel.transactions, counter.clock) == 0
    counter.clock.advance(timedelta(days=2))
    assert FORGET_MENU_SESSIONS.run(service.kernel.transactions, counter.clock) == 1
    assert query(CALLS) == [(0, 0)]


def test_a_closed_payment_is_not_offered(counter, seller) -> None:
    parcel = claimed(counter)
    done(counter.answer(parcel, "confirm"))
    call = seller.dial()
    assert "No buyer says" in call.type(item(call, "says they paid"))


def test_until_it_is_switched_on_no_seller_lets_a_parcel_go_here(
    counter, menu, seller, query
) -> None:
    claimed(counter)
    call = seller.dial()
    call.type(item(call, "says they paid"))
    counter.market.set(SWITCHES[1], value=False, version=1)
    assert "answer in EasyLocker on the web" in call.type("1")
    call = seller.dial()
    assert "answer in EasyLocker on the web" in call.type(item(call, "says they paid"))
    assert query(CLAIM) == [("CLAIMED_PAID", None)]
