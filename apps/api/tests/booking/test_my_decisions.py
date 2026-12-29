"""What only whoever holds the recipient's phone may decide. The danger is somebody close to them,
who knows the number and the digits."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import UUID

import pytest
from devdb.identity import done, refusal
from devdb.post import Post
from devdb.written import without_random
from sqlalchemy import event

from app.features.buyers.commands import sending_checks
from app.partners.buyers import collectors_for_the_counter
from easylocker_rules import generate_tracking_number

BUYER = "5678"
NEEDS_CHECK = (403, "phone_check_needed")


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def booked(trip, post) -> str:
    return trip.book()


@pytest.fixture
def waiting(trip, post) -> str:
    parcel = trip.at_point(trip.book())
    post.arrive()
    trip.clock.advance(timedelta(minutes=10))
    post.clear()
    return parcel


def ask(opened, wish="refuse"):
    return done(opened.send("POST", "/phone-checks", {"wish": wish}))


def proofs(post, phone=BUYER) -> list[str]:
    post.work()
    texts = [text for text in post.to(phone) if "on our page to" in text]
    return [re.search(r"type (\d{6}) on our page", text)[1] for text in texts]


def answer(opened, code):
    return opened.send("POST", "/phone-checks/answer", {"code": code})


@pytest.fixture
def holder(buyer, post):
    """A browser that typed the code we sent to the phone."""

    def new(parcel, wish="refuse"):
        opened = buyer(parcel)
        ask(opened, wish)
        assert done(answer(opened, proofs(post)[-1]))["result"] == "matched"
        return opened

    return new


def holds(opened) -> bool:
    return done(opened.send("GET", ""))["holds_the_phone"]


def page(opened):
    return done(opened.send("GET", "/parcel"))


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def link_for(trip, parcel) -> str:
    return done(trip.seller.send("POST", f"/parcels/{parcel}/buyer-links", {}))["link_token"]


CHANGES = [
    ("/refuse", {"reason": "NOT_ORDERED"}),
    ("/collector", {"name": "Mary Wanjiku"}),
    ("/collector/remove", {}),
]


@pytest.mark.parametrize(("path", "body"), CHANGES)
def test_number_and_digits_are_not_enough(trip, booked, buyer, path, body) -> None:
    opened = buyer(booked)
    assert refusal(opened.send("POST", path, body)) == NEEDS_CHECK
    assert trip.road.status(booked) == "READY"


def test_the_code_goes_to_the_phone_on_the_parcel_and_proves_it(post, booked, buyer) -> None:
    opened, other = buyer(booked), buyer(booked)
    assert ask(opened) == {"done": True}
    [code] = proofs(post)
    assert "refuse parcel" in post.to(BUYER)[-1]
    assert not holds(opened)
    assert done(answer(other, code))["result"] == "no_match"
    assert done(answer(opened, code))["result"] == "matched"
    assert (holds(opened), holds(other)) == (True, False)
    assert done(answer(opened, code))["result"] == "no_match"


def test_the_first_opener_of_a_link_can_prove_it_too(trip, post, booked, browser) -> None:
    reader = browser()
    done(reader.open_link(link_for(trip, booked)))
    ask(reader)
    assert done(answer(reader, proofs(post)[0]))["standing"] == "owner"
    done(reader.send("POST", "/refuse", {"reason": "NOT_ORDERED"}))


def test_it_is_good_for_two_weeks_and_this_browser(trip, booked, holder) -> None:
    opened = holder(booked)
    trip.clock.advance(timedelta(days=13, hours=23))
    assert holds(opened)
    trip.clock.advance(timedelta(hours=2))
    assert opened.standing == "nobody"


def test_three_a_day_and_the_answer_never_changes(trip, post, booked, buyer, limits) -> None:
    said = []
    for _ in range(5):
        said.append(ask(buyer(booked)))
        post.work()
        trip.clock.advance(timedelta(minutes=2))
    assert said == [{"done": True}] * 5
    assert len(set(proofs(post))) == 3


def test_presses_close_together_send_one_and_a_later_one_stops_it(
    trip, post, booked, buyer
) -> None:
    opened = buyer(booked)
    for _ in range(3):
        ask(opened)
    [first] = proofs(post)
    trip.clock.advance(timedelta(minutes=2))
    ask(opened)
    second = proofs(post)[-1]
    assert done(answer(opened, first))["result"] == "no_match"
    assert done(answer(opened, second))["result"] == "matched"


def test_five_wrong_tries_and_the_right_one_is_too_late(post, booked, buyer, limits) -> None:
    opened = buyer(booked)
    ask(opened)
    [code] = proofs(post)
    wrong = f"{(int(code) + 1) % 10**6:06d}"
    given = [answer(opened, wrong) for _ in range(5)]
    assert [one.status_code for one in given] == [200] * 4 + [429]
    assert [one.json()["tries_left"] for one in given[:4]] == [4, 3, 2, 1]
    assert refusal(answer(opened, code)) == (429, "too_many_tries")


def test_wrong_answers_look_the_same_when_nothing_was_sent(booked, buyer, limits) -> None:
    asked, never = buyer(booked), buyer(booked)
    ask(asked)
    shapes = [
        [(one.status_code, one.json().get("tries_left")) for one in tries]
        for tries in ([answer(who, "000000") for _ in range(5)] for who in (asked, never))
    ]
    assert shapes[0] == shapes[1]


def test_it_is_over_after_ten_minutes(trip, post, booked, buyer) -> None:
    opened = buyer(booked)
    ask(opened)
    [code] = proofs(post)
    trip.clock.advance(timedelta(minutes=10))
    assert done(answer(opened, code))["result"] == "no_match"


def test_a_corrected_phone_stops_the_check_and_what_it_proved(
    trip, post, booked, buyer, holder
) -> None:
    proved, asked = holder(booked), buyer(booked)
    trip.clock.advance(timedelta(minutes=2))
    ask(asked)
    code = proofs(post)[-1]
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(booked, "0722999111")
    for opened in (proved, asked):
        assert opened.standing == "nobody"
        assert refusal(answer(opened, code)) == (401, "open_your_parcel_first")


def locked(browser, number) -> None:
    for _ in range(5):
        browser("41.90.7.7").open(number, "0000")


def past_a_lock(opened, number):
    return opened.send("POST", "/phone-checks/locked-number", {"number": number})


@pytest.fixture
def number(booked, query) -> str:
    return query("SELECT tracking_number FROM parcel")[0][0]


def test_a_locked_number_opens_with_the_phone(post, browser, number, limits) -> None:
    locked(browser, number)
    opened = browser("41.90.7.7")
    assert refusal(opened.open(number, BUYER)) == (429, "too_many_tries")
    token = done(past_a_lock(opened, number))["check_token"]
    [code] = proofs(post)
    assert "to see parcel" in post.to(BUYER)[-1]
    got_in = opened._entering(
        "/phone-checks/locked-number/answer", {"check_token": token, "code": code}
    )
    assert done(got_in)["result"] == "matched"
    assert opened.standing == "owner"
    assert holds(opened)


def test_nothing_is_sent_for_a_number_that_is_open_or_unknown_and_nobody_can_tell(
    post, browser, number, limits
) -> None:
    unknown = generate_tracking_number(lambda _: 4)
    given = []
    for typed in (number, unknown):
        opened = browser()
        token = done(past_a_lock(opened, typed))["check_token"]
        tried = opened.send(
            "POST", "/phone-checks/locked-number/answer", {"check_token": token, "code": "123456"}
        )
        given.append((len(token), done(tried)))
    assert given[0] == given[1]
    assert proofs(post) == []


@pytest.fixture
def statements(trip):
    """What the database was asked, without the values."""
    engine = trip.market.service.kernel.transactions.sessions.kw["bind"]

    def during(work) -> list[str]:
        asked: list[str] = []

        def note(connection, cursor, statement, *rest) -> None:
            asked.append(statement)

        event.listen(engine, "before_cursor_execute", note)
        try:
            work()
        finally:
            event.remove(engine, "before_cursor_execute", note)
        return asked

    return during


@pytest.mark.parametrize("is_locked", [False, True])
def test_a_number_that_nobody_has_takes_the_same_work(
    browser, number, limits, statements, is_locked
) -> None:
    """Else the time an answer takes says which numbers exist."""

    def work_for(typed: str) -> tuple[list[str], list[str]]:
        opened, tokens = browser("41.90.7.7"), []
        for _ in range(5 if is_locked else 0):
            opened.open(typed, "0000")
        asking = statements(lambda: tokens.append(done(past_a_lock(opened, typed))["check_token"]))
        path = "/phone-checks/locked-number/answer"
        body = {"check_token": tokens[0], "code": "123456"}
        return asking, statements(lambda: opened.send("POST", path, body))

    assert work_for(number) == work_for(generate_tracking_number(lambda _: 4))


def test_numbers_that_nobody_has_use_up_nothing_for_everybody(
    trip, post, booked, browser, buyer, limits, monkeypatch
) -> None:
    monkeypatch.setattr(sending_checks, "MOST_IN_AN_HOUR", 1)
    unknown = generate_tracking_number(lambda _: 4)
    locked(browser, unknown)
    done(past_a_lock(browser("41.90.7.7"), unknown))
    post.work()
    ask(buyer(booked))
    assert len(proofs(post)) == 1


def test_whoever_holds_a_label_leaves_the_buyer_a_check(
    trip, post, booked, browser, buyer, number, limits
) -> None:
    opened = buyer(booked)
    locked(browser, number)
    for _ in range(4):
        done(past_a_lock(browser("41.90.7.7"), number))
        post.work()
        trip.clock.advance(timedelta(minutes=1))
    theirs = set(proofs(post))
    assert len(theirs) == 2
    ask(opened)
    [mine] = set(proofs(post)) - theirs
    assert done(answer(opened, mine))["result"] == "matched"


def test_above_a_limit_for_all_nothing_leaves_and_staff_hear_of_it(
    trip, post, booked, buyer, limits, monkeypatch, query
) -> None:
    monkeypatch.setattr(sending_checks, "MOST_IN_AN_HOUR", 1)
    ask(buyer(booked))
    assert len(proofs(post)) == 1
    for _ in range(3):
        assert ask(buyer(trip.book())) == {"done": True}
    assert len(proofs(post)) == 1
    told = (
        "SELECT count(DISTINCT person_id), count(*) FROM message WHERE kind = 'many_phone_checks'"
    )
    [[people, texts]] = query(told)
    assert people == texts > 0


def test_what_is_refused_before_it_leaves_is_not_sent(trip, post, booked, holder, query) -> None:
    assert trip.market.reserved(trip.point) == 1
    opened = holder(booked)
    post.clear()
    for _ in range(2):
        done(opened.send("POST", "/refuse", {"reason": "NOT_ORDERED"}))
    post.work()
    assert trip.road.status(booked) == "CANCELLED"
    assert trip.market.reserved(trip.point) == 0
    [told] = post.to(BUYER)
    assert "you refused parcel" in told
    assert "will not be sent" in told
    [seller] = [text for text in post.to(trip.seller.phone[-4:]) if "refused" in text]
    assert "do not send it" in seller
    shown = page(opened)
    assert (shown["status"], shown["refusal"]) == ("CANCELLED", None)
    assert shown["refused_early_at"] is not None
    noted = "SELECT snapshot->>'proved_by' FROM audit_entry WHERE action LIKE 'parcel.refused%'"
    assert query(noted) == [("phone_check",)]


def test_two_refusals_at_the_same_moment_are_one(post, booked, holder, trip) -> None:
    opened = holder(booked)
    post.clear()
    with ThreadPoolExecutor(6) as pool:
        given = pool.map(
            lambda _: opened.send("POST", "/refuse", {"reason": "NOT_ORDERED"}).status_code,
            range(6),
        )
        assert set(given) == {200}
    post.work()
    assert len(post.to(BUYER)) == 1


def test_a_seller_who_cancelled_is_not_said_to_be_the_buyer(trip, booked, buyer) -> None:
    body = {"version": trip.road.parcel(booked)["version"], "reason": "SOLD_ELSEWHERE"}
    done(trip.seller.send("POST", f"/parcels/{booked}/cancel", body))
    assert page(buyer(booked))["refused_early_at"] is None


def test_on_the_road_nobody_can_act_on_it(trip, post, booked, holder) -> None:
    opened = holder(booked)
    trip.at_hub(booked)
    answered = opened.send("POST", "/refuse", {"reason": "CHANGED_MIND"})
    assert answered.status_code == 409
    assert trip.road.status(booked) == "AT_HUB"


def test_at_the_shop_it_is_the_same_refusal_as_one_said_there(
    trip, post, waiting, holder, buyer
) -> None:
    opened = holder(waiting)
    done(opened.send("POST", "/refuse", {"reason": "CHANGED_MIND"}))
    post.work()
    known = trip.road.parcel(waiting)
    assert (known["status"], known["refusal_reason"]) == ("EXPIRED", "CHANGED_MIND")
    assert page(buyer(waiting))["refusal"]["by_themselves"] is True
    assert done(opened.send("GET", "/code"))["kind"] == "ready"


def test_what_the_shop_wrote_can_be_said_by_themselves_and_then_nobody_waits(
    trip, post, waiting, holder
) -> None:
    fields = {"parcel_id": waiting, "reason": "NOT_ORDERED"}
    trip.shop.device.record_unchecked("RECIPIENT_REFUSED", fields)
    trip.shop.sync()
    opened = holder(waiting)
    assert page(opened)["refusal"]["by_themselves"] is False
    assert refusal(trip.ask_back(waiting)) == (409, "buyer_may_object")
    for _ in range(2):
        done(opened.send("POST", "/refuse", {"reason": "CHANGED_MIND"}))
    assert page(opened)["refusal"]["by_themselves"] is True
    done(trip.ask_back(waiting))
    done(opened.send("POST", "/refuse", {"reason": "CHANGED_MIND"}))


def test_somebody_else_is_named_and_the_phone_hears_of_it(post, waiting, holder, query) -> None:
    opened = holder(waiting, "other_collector")
    post.clear()
    done(opened.send("POST", "/collector", {"name": "  Mary   Wanjiku-Otieno "}))
    post.work()
    [told] = post.to(BUYER)
    assert "somebody else collect" in told
    assert "Mary" not in told
    named = done(opened.send("GET", "/collector"))
    assert (named["name"], named["can_be_named"]) == ("Mary Wanjiku-Otieno", True)
    kept = str(query("SELECT snapshot FROM audit_entry")) + str(query("SELECT payload FROM outbox"))
    assert "Wanjiku-Otieno" not in kept


@pytest.mark.parametrize(
    "name",
    [
        "Mary",
        "M W",
        "Mary 0712345678",
        "Mary www.x.co",
        "Mary x.co",
        "Bit.ly Pay",
        "a@b c",
        "Mary <b>",
        "x" * 81,
    ],
)
def test_only_a_name_as_on_an_id_reaches_the_shop(waiting, holder, name) -> None:
    opened = holder(waiting)
    assert refusal(opened.send("POST", "/collector", {"name": name})) == (422, "invalid_name")


@pytest.mark.parametrize(
    "name", ["Mary Wanjiku", "Ng'ang'a Kamau", "Zoë O\u2019Neil", "J.K. Otieno Oloo"]
)
def test_names_as_people_have_them(waiting, holder, name) -> None:
    done(holder(waiting).send("POST", "/collector", {"name": name}))


def test_nobody_is_named_for_a_door_or_for_what_is_over(trip, post, holder, waiting) -> None:
    body = {"name": "Mary Wanjiku"}
    door = holder(trip.book_to_door())
    assert refusal(door.send("POST", "/collector", body)) == (409, "not_for_collecting")
    opened = holder(waiting)
    done(opened.send("POST", "/refuse", {"reason": "CHANGED_MIND"}))
    assert refusal(opened.send("POST", "/collector", body)) == (409, "not_for_collecting")


def test_taking_the_name_back_stops_the_code_they_may_know(trip, post, waiting, holder) -> None:
    opened = holder(waiting)
    done(opened.send("POST", "/collector", {"name": "Mary Wanjiku"}))
    [old] = trip.road.inbox.codes(waiting, "handover")
    for _ in range(2):
        done(opened.send("POST", "/collector/remove", {}))
    post.work()
    [_, new] = trip.road.inbox.codes(waiting, "handover")
    assert old != new
    named = done(opened.send("GET", "/collector"))
    assert (named["name"], named["code_was_replaced"]) == (None, True)


def test_before_a_code_was_sent_there_is_none_to_stop(trip, post, booked, holder) -> None:
    opened = holder(booked)
    done(opened.send("POST", "/collector", {"name": "Mary Wanjiku"}))
    done(opened.send("POST", "/collector/remove", {}))
    assert done(opened.send("GET", "/collector"))["code_was_replaced"] is False
    assert trip.road.inbox.codes(booked, "handover") == []


def test_names_cannot_be_changed_all_day(waiting, holder, limits) -> None:
    opened = holder(waiting)
    given = [
        opened.send("POST", "/collector", {"name": "Mary Wanjiku"}).status_code for _ in range(8)
    ]
    assert given == [200] * 6 + [429] * 2


def test_the_next_phone_does_not_see_whom_the_last_one_named(
    trip, post, booked, holder, buyer
) -> None:
    done(holder(booked).send("POST", "/collector", {"name": "Mary Wanjiku"}))
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(booked, "0722999111")
    assert done(buyer(booked, "9111").send("GET", "/collector"))["name"] is None


def test_what_we_sent_is_listed_without_what_it_said(trip, post, waiting, buyer) -> None:
    trip.clock.advance(timedelta(minutes=1))
    listed = done(buyer(waiting).send("GET", "/messages"))["items"]
    assert {item["kind"] for item in listed} == {"code_at_shop", "coming"}
    assert all(set(item) == {"kind", "at"} for item in listed)


def test_messages_people_can_do_without_are_stopped_for_the_phone(
    trip, post, waiting, buyer
) -> None:
    opened = buyer(waiting)
    before = done(opened.send("GET", "/preferences"))
    assert (before["stopped"], before["saved_at"]) == ([], None)
    chosen = {"language": "sw", "stopped": ["coming", "late"]}
    done(opened.send("POST", "/preferences", chosen))
    after = done(buyer(waiting).send("GET", "/preferences"))
    assert (after["language"], after["stopped"]) == ("sw", ["coming", "late"])
    assert moment(after["saved_at"]) == trip.clock.now()
    code = {"language": "sw", "stopped": ["code_at_shop"]}
    assert opened.send("POST", "/preferences", code).status_code == 422


def test_a_reader_changes_no_preferences(trip, booked, browser) -> None:
    reader = browser()
    done(reader.open_link(link_for(trip, booked)))
    assert refusal(reader.send("GET", "/preferences")) == (403, "digits_needed")
    assert refusal(reader.send("GET", "/collector")) == (403, "digits_needed")


def awaited(post, *parcels) -> dict[str, str]:
    seen = {}

    def look(uow, _) -> None:
        named = collectors_for_the_counter(uow.session, [UUID(parcel) for parcel in parcels])
        seen.update({str(parcel): collector.name for parcel, collector in named.items()})

    post._with(look)
    return seen


def test_the_counter_can_ask_whom_to_expect(trip, post, waiting, holder) -> None:
    other = trip.book()
    assert awaited(post, waiting, other) == {}
    opened = holder(waiting, "other_collector")
    done(opened.send("POST", "/collector", {"name": "Mary Wanjiku"}))
    assert awaited(post, waiting, other) == {waiting: "Mary Wanjiku"}
    done(opened.send("POST", "/collector/remove", {}))
    assert awaited(post, waiting, other) == {}


def test_the_counter_expects_nobody_once_the_phone_was_corrected_or_it_goes_back(
    trip, post, booked, waiting, holder
) -> None:
    for parcel in (booked, waiting):
        opened = holder(parcel, "other_collector")
        done(opened.send("POST", "/collector", {"name": "Mary Wanjiku"}))
    assert set(awaited(post, booked, waiting)) == {booked, waiting}
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(booked, "0722999111")
    assert set(awaited(post, booked, waiting)) == {waiting}
    done(holder(waiting).send("POST", "/refuse", {"reason": "NOT_ORDERED"}))
    assert awaited(post, booked, waiting) == {}


@pytest.mark.parametrize(
    ("page_in", "expected"), [("sw", "kwenye ukurasa wetu"), ("en", "on our page"), (None, None)]
)
def test_the_code_speaks_the_language_of_the_page(
    trip, post, waiting, buyer, page_in, expected
) -> None:
    """What they chose for messages is for messages. This one they read beside the page."""
    opened = buyer(waiting)
    chosen = "en" if page_in == "sw" else "sw"
    done(opened.send("POST", "/preferences", {"language": chosen, "stopped": []}))
    done(opened.send("POST", "/phone-checks", {"wish": "refuse", "language": page_in}))
    post.work()
    [text] = post.to(BUYER)
    assert (expected or "kwenye ukurasa wetu") in text
    assert done(opened.send("GET", "/preferences"))["language"] == chosen


def test_the_code_past_a_lock_speaks_the_language_of_the_page(
    post, browser, number, limits
) -> None:
    locked(browser, number)
    asked = {"number": number, "language": "sw"}
    done(browser("41.90.7.7").send("POST", "/phone-checks/locked-number", asked))
    post.work()
    assert "kwenye ukurasa wetu" in post.to(BUYER)[-1]


def test_the_code_that_proves_a_phone_is_kept_nowhere(post, booked, buyer, query, caplog) -> None:
    caplog.set_level("DEBUG")
    opened = buyer(booked)
    ask(opened)
    [code] = proofs(post)
    answered = answer(opened, code).text
    kept = [
        query(f"SELECT row_to_json(t)::text FROM {table} t")  # noqa: S608
        for table in ("buyer_phone_check", "message", "outbox", "audit_entry", "idempotency_record")
    ]
    logged = " ".join(str(vars(record)) for record in caplog.records)
    for text in (answered, str(kept), logged):
        assert code not in without_random(text)
