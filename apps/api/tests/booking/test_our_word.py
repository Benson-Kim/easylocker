"""Our staff wrote that the recipient has a parcel. No device recorded it, so the recipient hears
of it, can deny it for a while, and is told what came out."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.identity import done, refusal
from devdb.post import Post

from app.features.custody.domain.objection import (
    ANSWERS,
    HOLDER_OBJECTS,
    RECIPIENT_OBJECTS,
    SELLER_DID_NOT_ASK,
)
from app.features.custody.queries import may_still_change, nobody_answers_for, objection_is_open
from app.features.messages.domain.failure import Failure
from app.partners.messages import FOUND_FOR_OTHERS, FOUND_FOR_THE_RECIPIENT, TimeToObject
from device_sim.payloads import HolderRef

RECIPIENT = "5678"
DENIED = "/not-received"
OVER = timedelta(days=5)


def recipient(parcel: str) -> HolderRef:
    return HolderRef(kind="RECIPIENT", id=parcel)


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    trip.market.set("messages.support_phone", "0712 000 999")
    return post


@pytest.fixture
def given(trip, desk, post) -> str:
    """It waits at the shop, and two people wrote that its recipient has it."""
    parcel: str = trip.at_point(trip.book())
    post.work()
    post.clear()
    done(desk.correct(parcel, recipient(parcel), recipient_agrees=True))
    post.work()
    assert trip.road.status(parcel) == "DELIVERED"
    return parcel


@pytest.fixture
def ask(trip):
    def answers(question: Any, parcel: str, *more: Any) -> Any:
        with trip.market.service.kernel.transactions.sessions() as session:
            return question(session, UUID(parcel), *more)

    return answers


def is_open(trip, ask, parcel: str) -> bool:
    found: bool = ask(may_still_change, parcel, trip.clock.now())
    return found


def page_of(buyer, parcel: str) -> Any:
    return done(buyer(parcel).send("GET", "/parcel"))["our_word"]


def the_task(desk, parcel: str) -> Any:
    return desk.found(parcel, "unconfirmed")


def put_back(trip, desk, parcel: str, post: Post) -> None:
    done(desk.correct(parcel, trip.shop.holder))
    post.work()


def reaches_nobody(post: Post) -> None:
    for provider in (post.one, post.two):
        for message in list(provider.taken):
            post.report(provider, message.reference, Failure.WRONG_NUMBER)
        post.work()


def test_the_recipient_hears_it_with_a_way_to_deny_it(trip, desk, post, given, ask) -> None:
    [told] = post.to(RECIPIENT)
    assert "our staff wrote that you have parcel" in told
    assert "0712 000 999" in told or "0712000999" in told
    assert is_open(trip, ask, given)
    trip.clock.advance(OVER)
    post.arrive()
    assert not is_open(trip, ask, given)


def test_a_code_needs_no_such_message(trip, post, ask) -> None:
    parcel = trip.at_point(trip.book())
    post.clear()
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    assert trip.shop.sync() == [("APPLIED", None)]
    post.work()
    assert trip.road.status(parcel) == "DELIVERED"
    assert not any("our staff wrote" in text for text in post.to(RECIPIENT))
    assert not is_open(trip, ask, parcel)


def test_they_deny_it_on_their_page_once(trip, desk, given, buyer, ask) -> None:
    seen = page_of(buyer, given)
    assert (seen["denied_at"], seen["found"]) == (None, None)
    page = buyer(given)
    done(page.send("POST", DENIED, {}))
    assert refusal(page.send("POST", DENIED, {})) == (409, "already_said")
    assert page_of(buyer, given)["denied_at"]
    task = the_task(desk, given)
    assert (task["detail"], task["person_id"]) == ("RECIPIENT_OBJECTS", None)
    assert ask(objection_is_open, given)
    trip.clock.advance(OVER)
    assert is_open(trip, ask, given)


def test_our_staff_read_who_wrote_it_and_until_when_it_can_change(trip, desk, given, buyer) -> None:
    path = f"/parcels/{given}/our-word"
    read = done(desk.person().get(path))
    word = read["word"]
    assert read["may_still_change"]
    assert (word["giver_kind"], word["giver_id"]) == ("LOCATION", trip.shop.holder.id)
    assert word["correction_id"]
    assert len({one["id"] for one in word["people"]}) == 2
    assert all(one["name"] for one in word["people"])
    done(buyer(given).send("POST", DENIED, {}))
    assert done(desk.person().get(path))["word"]["objected"] == "on_the_page"
    other = trip.at_point(trip.book())
    assert done(desk.person().get(f"/parcels/{other}/our-word"))["word"] is None


def test_somebody_who_calls_is_written_down(trip, desk, given) -> None:
    first = desk.person()
    path = f"/parcels/{given}/not-received"
    assert refusal(first.send("POST", path, {"note": "Call 0722 004 321"}))[1] == "number_in_text"
    done(first.send("POST", path, {"note": "Was at work that day"}))
    task = the_task(desk, given)
    notes = done(first.get(f"/custody-exceptions/{task['id']}"))["notes"]
    assert [(note["kind"], note["text"]) for note in notes] == [("said", "Was at work that day")]
    assert trip.seller.send("POST", path, {"note": "x"}).status_code in {401, 403}


def test_only_our_own_word_can_be_denied(trip, desk, post, buyer) -> None:
    parcel = trip.at_point(trip.book())
    assert refusal(buyer(parcel).send("POST", DENIED, {})) == (409, "not_by_our_word")
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    assert refusal(buyer(parcel).send("POST", DENIED, {})) == (409, "not_by_our_word")
    assert done(buyer(parcel).send("GET", "/parcel"))["our_word"] is None


def test_after_the_time_they_have_to_call(trip, desk, given, buyer) -> None:
    trip.clock.advance(OVER)
    assert refusal(buyer(given).send("POST", DENIED, {})) == (409, "too_late_to_object")
    path = f"/parcels/{given}/not-received"
    done(desk.person().send("POST", path, {"note": "Was in hospital"}))
    done(desk.correct(given, trip.shop.holder))
    assert trip.road.status(given) == "AT_POINT"


def test_only_the_hours_count_in_which_somebody_answers(trip) -> None:
    friday_evening = datetime(2030, 3, 8, 18, 0, tzinfo=timezone.utc)
    with trip.market.service.kernel.transactions.sessions() as session:
        until = TimeToObject(session).until(friday_evening)
    assert until - friday_evening > timedelta(hours=24)


def test_a_message_that_never_arrived_keeps_it_open(trip, desk, post, given, ask) -> None:
    reaches_nobody(post)
    trip.clock.advance(OVER)
    assert is_open(trip, ask, given)
    done(desk.resolve(desk.person(), desk.found(given, "message_not_delivered"), "noted"))
    assert not is_open(trip, ask, given)


def test_whoever_wrote_it_does_not_say_that_the_recipient_was_reached(
    trip, desk, post, ask
) -> None:
    parcel = trip.at_point(trip.book())
    post.work()
    first, second = desk.person(), trip.support()
    written = done(desk.write(first, parcel, recipient(parcel), recipient_agrees=True))
    done(desk.apply(first, written, desk.approval(first, second, "correct_holder", written["id"])))
    post.work()
    reaches_nobody(post)
    task = desk.found(parcel, "message_not_delivered")
    needed = (403, "third_person_needed")
    path = f"/custody-exceptions/{task['id']}"
    third = trip.support()
    for person in (first, second):
        assert refusal(desk.resolve(person, task, "noted")) == needed
        review = person.send("POST", f"{path}/review", {"version": task["version"]})
        assert refusal(review) == needed
    taken = done(third.send("POST", f"{path}/review", {"version": task["version"]}))
    to = {"to_person": first.session()["person"]["id"], "note": "Yours"}
    handed = third.send("POST", f"{path}/hand-over", {"version": taken["version"], **to})
    assert refusal(handed) == needed
    trip.clock.advance(OVER)
    trip.sign_staff_in()
    assert is_open(trip, ask, parcel)
    done(desk.resolve(trip.support(), taken, "noted"))
    assert not is_open(trip, ask, parcel)


def test_nobody_with_a_part_decides_or_is_handed_it(trip, desk, post, buyer) -> None:
    parcel = trip.at_point(trip.book())
    first, second = desk.person(), trip.support()
    written = done(desk.write(first, parcel, recipient(parcel), recipient_agrees=True))
    agreed = desk.approval(first, second, "correct_holder", written["id"])
    third, fourth = trip.support(), trip.support()
    done(desk.apply(third, written, agreed))
    done(buyer(parcel).send("POST", DENIED, {}))
    task = the_task(desk, parcel)
    needed = (403, "third_person_needed")
    for person in (first, second, third):
        assert refusal(desk.resolve(person, task, "noted", answer="record_found")) == needed
    review = f"/custody-exceptions/{task['id']}/review"
    assert refusal(second.send("POST", review, {"version": task["version"]})) == needed
    taken = done(fourth.send("POST", review, {"version": task["version"]}))
    to = {"to_person": first.session()["person"]["id"], "note": "Yours"}
    path = f"/custody-exceptions/{task['id']}/hand-over"
    assert refusal(fourth.send("POST", path, {"version": taken["version"], **to})) == needed
    done(desk.resolve(fourth, taken, "noted", answer="record_found"))


def test_two_who_wrote_it_can_put_it_right_and_a_third_ends_it(trip, desk, post, buyer) -> None:
    parcel = trip.at_point(trip.book())
    first, second = desk.person(), trip.support()
    for holder in (recipient(parcel), trip.shop.holder):
        more = {"recipient_agrees": True} if holder.kind == "RECIPIENT" else {}
        written = done(desk.write(first, parcel, holder, **more))
        agreed = desk.approval(first, second, "correct_holder", written["id"])
        done(desk.apply(first, written, agreed))
        if holder.kind == "RECIPIENT":
            done(buyer(parcel).send("POST", DENIED, {}))
    task = the_task(desk, parcel)
    refused = desk.resolve(first, task, "noted", answer="our_mistake")
    assert refusal(refused) == (403, "third_person_needed")
    done(desk.resolve(trip.support(), task, "noted", answer="our_mistake"))


def test_they_are_right_and_get_it_with_a_new_code(trip, desk, post, given, buyer, ask) -> None:
    before = trip.road.code(given, "handover")
    done(buyer(given).send("POST", DENIED, {}))
    task, judge = the_task(desk, given), desk.person()
    too_soon = desk.resolve(judge, task, "noted", answer="our_mistake")
    assert refusal(too_soon) == (409, "record_unchanged")
    trip.clock.advance(timedelta(days=9))
    post.clear()
    put_back(trip, desk, given, post)
    assert trip.road.status(given) == "AT_POINT"
    after = trip.road.code(given, "handover")
    assert after != before
    assert any(after in text for text in post.to(RECIPIENT))
    parcel = trip.road.parcel(given)
    assert parcel["pickup_deadline"] > (trip.clock.now() + timedelta(hours=20)).isoformat()

    done(desk.resolve(desk.person(), task, "noted", answer="our_mistake"))
    post.work()
    assert any("it was our mistake" in text for text in post.to(RECIPIENT))
    assert not is_open(trip, ask, given)
    trip.shop.fetch()
    assert trip.shop.enter(given, after, RECIPIENT).outcome == "ACCEPTED"
    assert trip.shop.sync() == [("APPLIED", None)]
    assert trip.road.status(given) == "DELIVERED"


def test_it_goes_back_only_to_where_it_was_and_only_when_denied(trip, desk, given, buyer) -> None:
    refused = desk.write(desk.person(), given, trip.shop.holder)
    assert refusal(refused) == (409, "nobody_objects")
    done(buyer(given).send("POST", DENIED, {}))
    refused = desk.write(desk.person(), given, trip.rider.holder)
    assert refusal(refused) == (409, "back_to_the_giver")
    done(desk.correct(given, trip.shop.holder))


def test_an_objection_ends_only_with_a_sentence_that_fits(trip, desk, given, buyer, ask) -> None:
    done(buyer(given).send("POST", DENIED, {}))
    task, judge = the_task(desk, given), desk.person()
    assert refusal(desk.resolve(judge, task, "noted")) == (409, "answer_needed")
    wrong = desk.resolve(judge, task, "noted", answer="nobody_asked")
    assert refusal(wrong) == (422, "answer_does_not_fit")
    done(desk.resolve(judge, task, "noted", answer="not_found"))
    assert ask(nobody_answers_for, given)
    assert page_of(buyer, given)["found"] == "not_found"


def test_the_outcome_names_nobody(trip, desk, post, given, buyer) -> None:
    done(buyer(given).send("POST", DENIED, {}))
    judge = desk.person()
    post.clear()
    why = "Grace at the counter described him"
    task = the_task(desk, given)
    done(desk.resolve(judge, task, "noted", why, answer="taker_described"))
    post.work()
    [told] = post.to(RECIPIENT)
    assert "could describe who took it" in told
    assert "Grace" not in told
    assert "Grace" not in str(done(buyer(given).send("GET", "/parcel")))


def test_whoever_answers_for_it_reads_why(trip, desk, post) -> None:
    parcel, victim = trip.at_point(trip.book()), trip.road.rider()
    done(desk.correct(parcel, victim.holder))
    [mine] = done(victim.person.get("/account/corrections"))["items"]
    done(victim.person.send("POST", f"/custody-corrections/{mine['id']}/objection"))
    task = the_task(desk, parcel)
    judge = desk.person()
    too_soon = desk.resolve(judge, task, "noted", answer="our_mistake")
    assert refusal(too_soon) == (409, "record_unchanged")
    post.clear()
    done(desk.resolve(judge, task, "noted", answer="seen_there"))
    post.work()
    [told] = post.to(victim.person.phone[-4:])
    assert "it was seen with you" in told
    [mine] = done(victim.person.get("/account/corrections"))["items"]
    assert (mine["objection"], mine["answer"]) == ("resolved", "seen_there")


def test_nobody_knows_whether_it_arrived_so_somebody_calls(trip, desk, given, post, ask) -> None:
    for _ in range(12):
        post.after(hours=1)
    assert desk.found(given, "message_not_delivered")
    assert is_open(trip, ask, given)


def test_other_tasks_take_no_such_sentence(trip, desk, post, given) -> None:
    reaches_nobody(post)
    task = desk.found(given, "message_not_delivered")
    refused = desk.resolve(desk.person(), task, "noted", answer="our_mistake")
    assert refusal(refused)[0] in {409, 422}


def test_every_answer_has_its_sentence_in_both_languages() -> None:
    assert set(FOUND_FOR_THE_RECIPIENT) == ANSWERS[RECIPIENT_OBJECTS]
    assert set(FOUND_FOR_OTHERS) == ANSWERS[HOLDER_OBJECTS] | ANSWERS[SELLER_DID_NOT_ASK]
    for sentences in (*FOUND_FOR_THE_RECIPIENT.values(), *FOUND_FOR_OTHERS.values()):
        assert set(sentences) == {"en", "sw"}
        assert max(map(len, sentences.values())) <= 76


def test_nobody_else_denies_it(trip, browser, given) -> None:
    assert refusal(browser().send("POST", DENIED, {})) == (401, "open_your_parcel_first")
    unknown = f"/parcels/{uuid4()}/not-received"
    trip.sign_staff_in()
    assert trip.support().send("POST", unknown, {"note": "Says no"}).status_code == 409
