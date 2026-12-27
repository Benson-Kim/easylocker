"""A buyer at the counter says "I have paid". The people who can answer hear it in that moment, and
nobody says that the seller was asked before it is true."""

from datetime import timedelta

import pytest
from devdb.identity import done, moment
from devdb.written import without_random

APPLIED = ("APPLIED", None)


def claimed(counter) -> str:
    parcel = counter.waiting()
    assert counter.send(counter.claiming(parcel)) == [APPLIED]
    return parcel


def asked(counter, parcel):
    found = counter.payment(parcel)
    return found["seller_asked_at"], found["seller_asked_by"], found["seller_ask_failed_at"]


def clock_of(counter) -> str:
    return counter.clock.now().isoformat().replace("+00:00", "Z")


def test_everyone_who_can_answer_is_asked_at_once_with_what_they_need(counter) -> None:
    service = counter.market.service
    clerk = service.join(counter.seller, "seller_staff")
    parcel = claimed(counter)

    assert asked(counter, parcel) == (None, None, None)
    counter.messages()

    assert {question.phone.reveal() for question in counter.asked} == {
        counter.seller.phone,
        clerk.phone,
    }
    assert asked(counter, parcel) == (clock_of(counter), "sms", None)
    text = counter.asked[0].text
    tracking = done(counter.seller.get(f"/parcels/{parcel}"))["tracking_number"]
    for needed in (tracking, "KES 500.00", "ending 01", "your own M-Pesa first"):
        assert needed in text
    for never in ("http", "www", "55501", "712345678", "offline"):
        assert never not in without_random(text)


def test_a_repeat_asks_nobody_and_a_new_claim_after_a_no_asks_again(counter) -> None:
    parcel = claimed(counter)
    first = counter.claiming(parcel)
    assert counter.send(first, first) == [APPLIED, ("DUPLICATE", None)]
    counter.messages()
    assert len(counter.asked) == 1

    done(counter.answer(parcel, "dispute"))
    counter.clock.advance(timedelta(minutes=2))
    assert counter.send(counter.claiming(parcel)) == [APPLIED]
    assert asked(counter, parcel) == (None, None, None)
    counter.messages()

    assert len(counter.asked) == 2
    assert asked(counter, parcel)[0] == clock_of(counter)


def test_a_buyer_cannot_use_us_to_disturb_a_seller(counter) -> None:
    parcel = claimed(counter)
    for _ in range(10):
        counter.send(counter.claiming(parcel))
        if counter.payment(parcel)["status"] == "CLAIMED_PAID":
            done(counter.answer(parcel, "dispute"))
    counter.messages()
    counter.asked.clear()
    for _ in range(10):
        counter.send(counter.claiming(parcel))
    counter.messages()

    assert counter.asked == []
    assert counter.payment(parcel)["claims"] == 3


def test_a_shop_that_does_not_have_the_parcel_reaches_nobody(counter, query) -> None:
    parcel, stranger = counter.waiting(), counter.crew.phone()

    counter.send(counter.claiming(parcel, stranger), unit=stranger)
    counter.messages()

    assert counter.asked == []
    waiting = "SELECT count(*) FROM outbox WHERE topic = 'pay_on_delivery.seller_asked'"
    assert query(waiting) == [(0,)]


def test_a_seller_who_could_not_be_reached_is_said_to_be_so_until_somebody_was(counter) -> None:
    parcel = claimed(counter)
    counter.provider_is_down = True
    failed_at = clock_of(counter)
    counter.messages()
    assert asked(counter, parcel) == (None, None, failed_at)

    counter.provider_is_down = False
    counter.after(minutes=5)
    counter.messages()

    assert asked(counter, parcel) == (clock_of(counter), "sms", None)


def test_the_steps_count_from_the_claim_and_not_from_the_message(counter) -> None:
    claimed(counter)
    counter.provider_is_down = True
    counter.messages()

    assert [counter.after(minutes=wait) for wait in (4, 1, 9, 1)] == [0, 1, 0, 1]


def test_nobody_is_asked_what_is_answered(counter) -> None:
    parcel = claimed(counter)
    done(counter.answer(parcel, "confirm"))
    counter.messages()

    assert counter.asked == []


def test_a_claim_that_waited_on_an_offline_phone_says_when_it_was_made(counter) -> None:
    parcel = counter.waiting()
    made_at = clock_of(counter)
    event = counter.claiming(parcel)
    counter.clock.advance(timedelta(hours=6))
    assert counter.send(event) == [APPLIED]
    counter.messages()

    found = counter.payment(parcel)
    assert (found["claim_made_at"], found["claimed_at"]) == (made_at, clock_of(counter))
    [question] = counter.asked
    here = timedelta(hours=3)
    for time in (moment(made_at) + here, counter.clock.now() + here):
        assert f"{time:%d %b %H:%M}" in question.text
    assert "offline" in question.text


@pytest.mark.parametrize("secret", ["712345678", "55501", "500.00"])
def test_a_question_does_not_print_what_is_in_it(counter, query, secret) -> None:
    claimed(counter)
    kept = str(query("SELECT payload FROM outbox WHERE topic LIKE 'pay_on_delivery.%'"))
    counter.messages()

    assert secret not in without_random(kept + repr(counter.asked))
