"""Another number for a recipient. Whoever has the number gets the code, so this is also how a
parcel would be stolen: each test is somebody who tries, or somebody who has to be able to."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from devdb.identity import Person, done, refusal
from devdb.post import Post

from app.features.messages.domain.failure import Failure
from device_sim.payloads import HolderRef

OLD, NEW = "5678", "4321"
NEW_NUMBER = "0722004321"
WAIT = timedelta(minutes=121)


def midnight(now: datetime) -> datetime:
    local = now.astimezone(ZoneInfo("Africa/Nairobi"))
    return local.replace(hour=0, minute=0, second=0, microsecond=0)


@dataclass
class Numbers:
    """People of support, the seller, and everybody's phone."""

    trip: Any
    post: Post

    def person(self) -> Person:
        self.trip.sign_staff_in()
        return self.trip.support()

    @property
    def seller(self) -> Person:
        return self.trip.market.service.sign_in_again(self.trip.seller)

    def ask(self, person: Person, parcel: str, number: str = NEW_NUMBER, **changes: Any) -> Any:
        body = {
            "phone": {"number": number, "confirmation": number},
            "because": "mistyped",
            "evidence": "The seller called from the shop's number and read it back",
            **changes,
        }
        return person.send("POST", f"/parcels/{parcel}/recipient-phone-changes", body)

    def step(self, person: Person, change: Any, name: str, **body: Any) -> Any:
        version = done(person.get(f"/recipient-phone-changes/{change['id']}"))["version"]
        path = f"/recipient-phone-changes/{change['id']}/{name}"
        return person.send("POST", path, {"version": version, **body})

    def approval(self, asks: Person, agrees: Person, change: Any) -> str:
        kind = {"kind": "change_recipient_phone", "subject_id": change["id"], "reason": "Checked"}
        asked = done(asks.send("POST", "/approvals", kind))
        done(agrees.send("POST", f"/approvals/{asked['id']}/approve", {"version": 1}))
        approval: str = asked["id"]
        return approval

    def written(self, parcel: str, person: Person | None = None, **changes: Any) -> Any:
        return done(self.ask(person or self.person(), parcel, **changes))

    def started(self, parcel: str, first: Person | None = None, **changes: Any) -> Any:
        """Written, the seller said yes, two agreed, and both sides were told."""
        first = first or self.person()
        change, second = self.written(parcel, first, **changes), self.trip.support()
        done(self.step(self.seller, change, "seller-answer", agrees=True))
        agreed = self.approval(first, second, change)
        began = done(self.step(first, change, "start", approval_id=agreed))
        self.post.work()
        return began

    def status(self, change: Any) -> str:
        found: str = done(self.person().get(f"/recipient-phone-changes/{change['id']}"))["status"]
        return found

    def code(self, parcel: str) -> str:
        code: str = self.trip.road.inbox.codes(parcel, "handover")[-1]
        return code


@pytest.fixture
def numbers(trip) -> Numbers:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    trip.market.set("messages.support_phone", "0712 000 999")
    return Numbers(trip, post)


@pytest.fixture
def waiting(trip, numbers) -> str:
    """At the shop, and the code is with whoever has the number that was typed."""
    parcel = trip.at_point(trip.book())
    numbers.post.clear()
    return parcel


# The way it is meant


def test_the_right_person_gets_a_new_code_after_the_wait(trip, numbers, waiting) -> None:
    before = numbers.code(waiting)
    change = numbers.started(waiting)
    assert change["status"] == "waiting"
    [told] = numbers.post.to(OLD)
    assert "another phone will get the code" in told
    assert before not in told
    assert numbers.post.to(NEW) == []

    numbers.post.arrive()
    numbers.post.after(minutes=119)
    assert numbers.post.let_numbers_go_on() == 0
    numbers.post.after(minutes=2)
    assert numbers.post.let_numbers_go_on() == 1

    [first] = numbers.post.to(NEW)
    after = numbers.code(waiting)
    assert after != before
    assert after in first
    assert "new code" not in first, "They never had another one"
    assert len(numbers.post.to(OLD)) == 1
    trip.shop.fetch()
    assert trip.shop.enter(waiting, after, NEW).outcome == "ACCEPTED"
    assert trip.shop.sync() == [("APPLIED", None)]
    assert trip.road.status(waiting) == "DELIVERED"


def test_no_code_opens_it_from_the_moment_two_agreed(trip, numbers, waiting) -> None:
    trip.shop.fetch()
    assert trip.shop.holds_code_for(waiting)
    numbers.started(waiting)
    trip.shop.fetch()
    assert not trip.shop.holds_code_for(waiting)


def test_the_seller_corrects_it_alone_before_it_leaves(trip, numbers, query) -> None:
    parcel = trip.book()
    phone = {"number": NEW_NUMBER, "confirmation": NEW_NUMBER}
    path = f"/parcels/{parcel}/recipient-phone"
    done(trip.seller.send("POST", path, {"version": 1, "phone": phone}))
    trip.at_point(parcel)
    assert numbers.post.to(OLD) == []
    assert numbers.code(parcel) in numbers.post.to(NEW)[-1]


def test_a_seller_asks_themselves_and_that_is_their_yes(trip, numbers, waiting) -> None:
    change = numbers.written(waiting, numbers.seller)
    numbers.post.work()
    assert change["seller_agreed_at"]
    first, second = numbers.person(), trip.support()
    [task] = numbers.post.rows(first, f"/custody-exceptions?parcel_id={waiting}&status=open")
    assert task["kind"] == "number_change_asked"
    agreed = numbers.approval(first, second, change)
    done(numbers.step(second, change, "start", approval_id=agreed))
    numbers.post.work()
    trip.road.run_job("custody.watch_parcels")
    path = f"/custody-exceptions?parcel_id={waiting}&status=open"
    assert done(numbers.person().get(path))["items"] == []


def test_a_code_that_a_stranger_locked_does_not_stop_the_right_person(
    trip, numbers, waiting
) -> None:
    for _ in range(5):
        trip.shop.enter(waiting, "000000")
    trip.shop.sync()
    numbers.post.work()
    numbers.started(waiting)
    numbers.post.arrive()
    trip.clock.advance(WAIT)
    assert numbers.post.let_numbers_go_on() == 1
    trip.shop.fetch()
    assert trip.shop.enter(waiting, numbers.code(waiting), NEW).outcome == "ACCEPTED"


# Somebody of support


def test_one_person_of_support_changes_nothing(trip, numbers, waiting) -> None:
    person = numbers.person()
    change = numbers.written(waiting, person)
    done(numbers.step(numbers.seller, change, "seller-answer", agrees=True))
    body = {"kind": "change_recipient_phone", "subject_id": change["id"], "reason": "Me"}
    asked = done(person.send("POST", "/approvals", body))
    path = f"/approvals/{asked['id']}/approve"
    assert refusal(person.send("POST", path, {"version": 1}))[1] == "second_person_needed"
    refused = numbers.step(person, change, "start", approval_id=asked["id"])
    assert refusal(refused) == (409, "approval_needed")
    trip.shop.fetch()
    assert trip.shop.holds_code_for(waiting)


def test_two_of_support_cannot_do_it_without_the_seller(trip, numbers, waiting) -> None:
    first, second = numbers.person(), trip.support()
    change = numbers.written(waiting, first)
    agreed = numbers.approval(first, second, change)
    refused = numbers.step(first, change, "start", approval_id=agreed)
    assert refusal(refused) == (409, "seller_must_agree")
    answered = numbers.step(first, change, "seller-answer", agrees=True)
    assert answered.status_code == 403


def test_an_approval_for_one_number_is_not_good_for_another(trip, numbers, waiting) -> None:
    first, second = numbers.person(), trip.support()
    change = numbers.written(waiting, first)
    agreed = numbers.approval(first, second, change)
    done(numbers.step(second, change, "stop", note="It was the wrong one"))
    other = numbers.written(waiting, first, number="0733009999")
    done(numbers.step(numbers.seller, other, "seller-answer", agrees=True))
    refused = numbers.step(first, other, "start", approval_id=agreed)
    assert refusal(refused) == (409, "approval_needed")


def test_nobody_decides_about_a_number_of_their_own(trip, numbers) -> None:
    person = numbers.person()
    mine = {"number": person.phone, "confirmation": person.phone}
    theirs = trip.at_point(trip.book(recipient={"name": "Me", "phone": mine}))
    assert refusal(numbers.ask(person, theirs)) == (403, "own_parcel")
    first, second = numbers.person(), trip.support()
    change = numbers.written(theirs, first)
    done(numbers.step(numbers.seller, change, "seller-answer", agrees=True))
    person = trip.market.service.sign_in_again(person)
    ask = {"kind": "change_recipient_phone", "subject_id": change["id"], "reason": "Checked"}
    assert refusal(person.send("POST", "/approvals", ask)) == (403, "own_parcel")
    asked = done(first.send("POST", "/approvals", ask))
    approve = f"/approvals/{asked['id']}/approve"
    assert refusal(person.send("POST", approve, {"version": 1})) == (403, "own_parcel")
    done(second.send("POST", approve, {"version": 1}))
    refused = numbers.step(person, change, "start", approval_id=asked["id"])
    assert refusal(refused) == (403, "own_parcel")


def test_the_wait_is_not_one_persons_to_shorten(trip, numbers) -> None:
    body = {"version": 0, "value": 15}
    refused = trip.market.operations.send("PUT", "/settings/recipients.number_wait_minutes", body)
    assert refusal(refused)[0] == 409


def test_what_starts_at_night_waits_for_the_morning(trip, numbers, waiting) -> None:
    trip.clock.advance(timedelta(hours=22) - (trip.clock.now() - midnight(trip.clock.now())))
    started = numbers.started(waiting)
    began, ends = (
        datetime.fromisoformat(started[name].replace("Z", "+00:00"))
        for name in ("started_at", "takes_effect_at")
    )
    assert ends - began > timedelta(hours=8)


# Riders, shops, the seller


@pytest.mark.parametrize("who", ["rider", "support", "seller"])
def test_the_code_never_goes_to_somebody_with_a_part_in_it(trip, numbers, waiting, who) -> None:
    person = numbers.person()
    phones = {
        "rider": trip.rider.person.phone,
        "support": trip.support().phone,
        "seller": trip.seller.phone,
    }
    refused = numbers.ask(person, waiting, phones[who])
    assert refusal(refused) == (409, "number_of_somebody_involved")


def test_a_seller_who_moves_it_to_a_friend_is_stopped_by_the_buyer(
    trip, numbers, waiting, buyer
) -> None:
    """The buyer paid the seller before, and holds the number the parcel was booked with."""
    first, second = numbers.person(), trip.support()
    change = numbers.written(waiting, numbers.seller, because="new_number")
    agreed = numbers.approval(first, second, change)
    done(numbers.step(first, change, "start", approval_id=agreed))
    numbers.post.work()
    page = buyer(waiting)
    shown = done(page.send("GET", "/parcel"))["number_change"]
    assert shown == {"takes_effect_at": shown["takes_effect_at"], "is_stopped": False}
    done(page.send("POST", "/number-change/stop", {}))
    done(page.send("POST", "/number-change/stop", {}))
    numbers.post.arrive()
    numbers.post.after(hours=30)
    assert numbers.post.let_numbers_go_on() == 0
    assert numbers.post.to(NEW) == []

    for one in (first, second):
        one = trip.market.service.sign_in_again(one)
        refused = numbers.step(one, change, "decide", stands=True, note="It is fine")
        assert refusal(refused) == (403, "third_person_needed")
    numbers.post.clear()
    done(numbers.step(numbers.person(), change, "decide", stands=False, note="The buyer is real"))
    numbers.post.work()
    [again] = numbers.post.to(OLD)
    assert numbers.code(waiting) in again


def test_another_seller_finds_nothing(trip, numbers, waiting) -> None:
    change = numbers.written(waiting)
    other = trip.market.seller("Other Shop")
    assert other.get(f"/recipient-phone-changes/{change['id']}").status_code == 404
    assert numbers.ask(other, waiting).status_code == 404
    body = {"version": 1, "agrees": True}
    path = f"/recipient-phone-changes/{change['id']}/seller-answer"
    assert other.send("POST", path, body).status_code == 404


# Somebody who has the old phone, or says that they lost it


def test_the_old_number_can_do_nothing_else_meanwhile(
    trip, numbers, waiting, buyer, browser
) -> None:
    page = buyer(waiting)
    numbers.started(waiting)
    assert refusal(page.send("POST", "/code", {})) == (409, "no_code_needed")
    numbers.post.arrive()
    trip.clock.advance(WAIT)
    numbers.post.let_numbers_go_on()
    assert page.standing == "nobody"
    [[number]] = [[trip.road.parcel(waiting)["tracking_number"]]]
    assert done(browser().open(number, OLD))["result"] == "no_match"
    assert done(browser().open(number, NEW))["result"] == "matched"


def test_a_phone_that_is_off_is_waited_for(trip, numbers, waiting) -> None:
    change = numbers.started(waiting)
    trip.clock.advance(WAIT)
    assert numbers.post.let_numbers_go_on() == 0
    assert numbers.status(change) == "waiting"
    trip.clock.advance(timedelta(hours=22))
    assert numbers.post.let_numbers_go_on() == 1


def test_a_number_that_does_not_exist_is_not_waited_for(trip, numbers, waiting) -> None:
    numbers.started(waiting)
    for provider in (numbers.post.one, numbers.post.two):
        for message in list(provider.taken):
            numbers.post.report(provider, message.reference, Failure.WRONG_NUMBER)
        numbers.post.work()
    trip.clock.advance(WAIT)
    assert numbers.post.let_numbers_go_on() == 1


# The parcel meanwhile


def test_the_time_to_collect_does_not_run_out_meanwhile(trip, numbers, waiting) -> None:
    trip.clock.advance(timedelta(days=6, hours=20))
    numbers.started(waiting)
    trip.clock.advance(timedelta(hours=12))
    trip.expire()
    trip.sign_staff_in()
    assert trip.road.status(waiting) == "AT_POINT"
    numbers.post.arrive()
    numbers.post.let_numbers_go_on()
    parcel = trip.road.parcel(waiting)
    assert parcel["pickup_deadline"] > (trip.clock.now() + timedelta(hours=20)).isoformat()


def test_a_parcel_that_goes_back_needs_no_number(trip, numbers) -> None:
    parcel = trip.at_hub(trip.book())
    change = numbers.written(parcel)
    trip.clock.advance(timedelta(minutes=5))
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()
    trip.clock.advance(timedelta(days=30))
    trip.expire()
    assert numbers.post.let_numbers_go_on() == 1
    assert numbers.status(change) == "overtaken"


def test_only_one_at_a_time_and_only_after_it_left(trip, numbers, waiting) -> None:
    numbers.written(waiting)
    assert refusal(numbers.ask(numbers.person(), waiting)) == (409, "change_open")
    booked = trip.book()
    assert refusal(numbers.ask(numbers.person(), booked)) == (409, "seller_can_correct")
    phone = {"number": NEW_NUMBER, "confirmation": NEW_NUMBER}
    version = trip.road.parcel(waiting)["version"]
    path = f"/parcels/{waiting}/recipient-phone"
    refused = numbers.seller.send("POST", path, {"version": version, "phone": phone})
    assert refusal(refused) == (409, "parcel_has_left")


# What is said and shown


def test_no_number_is_in_what_is_shown_typed_or_kept(trip, numbers, waiting, query, caplog) -> None:
    caplog.set_level("DEBUG")
    person = numbers.person()
    refused = numbers.ask(person, waiting, evidence="Call her on 0722 004 321")
    assert refusal(refused)[1] == "number_in_text"
    change = numbers.started(waiting, person)
    whole = trip.support().get(f"/recipient-phone-changes/{change['id']}").text
    audit = str(query("SELECT snapshot FROM audit_entry"))
    for text in (whole, audit, caplog.text):
        assert NEW_NUMBER[1:] not in text
        assert "712345678" not in text
    path = f"/parcels/{waiting}/recipient-phone-changes/{change['id']}/numbers"
    assert done(trip.support().get(path))["asked_for"] == "+254722004321"
    [[count]] = query(
        "SELECT count(*) FROM audit_entry WHERE action = 'recipient_phone.numbers_shown'"
    )
    assert count == 1
    assert numbers.seller.get(path).status_code == 403


def test_the_second_person_sees_what_else_this_colleague_asked_for(trip, numbers) -> None:
    person = numbers.person()
    first, second = trip.at_point(trip.book()), trip.at_hub(trip.book())
    numbers.written(first, person)
    change = numbers.written(second, person)
    seen = done(trip.support().get(f"/recipient-phone-changes/{change['id']}"))["besides"]
    assert seen == {"of_this_parcel": 0, "written_by_this_person": 1, "to_this_number": 1}
    theirs = done(numbers.seller.get(f"/recipient-phone-changes/{change['id']}"))
    assert (theirs["written_by_name"], theirs["evidence"], theirs["besides"]) == (None, None, None)


# Around it


def test_support_has_no_other_way_to_a_code_meanwhile(trip, numbers, waiting) -> None:
    person = numbers.person()
    [old] = [
        item
        for item in done(person.get(f"/parcels/{waiting}/access-grants"))["items"]
        if item["purpose"] == "handover"
    ]
    numbers.started(waiting, person)
    again = person.send("POST", f"/access-grants/{old['id']}/resend", {"reason": "lost"})
    assert not again.is_success
    [now] = [
        item
        for item in done(person.get(f"/parcels/{waiting}/access-grants"))["items"]
        if item["id"] == old["id"]
    ]
    body = {"version": now["version"], "reason": "not_working", "person_checked": True}
    replaced = person.send("POST", f"/access-grants/{old['id']}/replace", body)
    assert not replaced.is_success


def test_a_shop_without_network_that_gives_it_out_is_found_out(trip, numbers, waiting) -> None:
    """Its phone still knows the old code. The parcel is gone, so nobody is sent another code, and
    somebody finds out who has it."""
    code = numbers.code(waiting)
    change = numbers.started(waiting)
    trip.shop.has_network = False
    assert trip.shop.enter(waiting, code).outcome == "ACCEPTED"
    trip.shop.has_network = True
    [(outcome, _)] = trip.shop.sync()
    numbers.post.arrive()
    trip.clock.advance(WAIT)
    numbers.post.let_numbers_go_on()
    assert outcome == "APPLIED"
    assert numbers.status(change) == "overtaken"
    assert numbers.post.to(NEW) == []
    [task] = numbers.post.rows(
        numbers.person(), f"/custody-exceptions?parcel_id={waiting}&status=open"
    )
    assert task["kind"] == "given_to_earlier_number"


def test_the_wrong_objection_is_settled_by_a_third_person(trip, numbers, waiting, buyer) -> None:
    """Somebody who knows the number and digits stops it out of spite."""
    page = buyer(waiting)
    change = numbers.started(waiting)
    done(page.send("POST", "/number-change/stop", {}))
    numbers.post.work()
    third = numbers.person()
    [task] = numbers.post.rows(third, f"/custody-exceptions?parcel_id={waiting}&status=open")
    assert (task["kind"], bool(task["due_at"])) == ("number_change_objected", True)
    trip.clock.advance(WAIT)
    third = trip.market.service.sign_in_again(third)
    done(numbers.step(third, change, "decide", stands=True, note="The seller knows her"))
    done(page.send("POST", "/number-change/stop", {}))
    assert numbers.post.let_numbers_go_on() == 1
    assert numbers.status(change) == "done"
    assert refusal(page.send("POST", "/number-change/stop", {}))[0] == 401


def test_two_who_start_it_at_once_start_it_once(trip, numbers, waiting) -> None:
    first, second = numbers.person(), trip.support()
    change = numbers.written(waiting, first)
    done(numbers.step(numbers.seller, change, "seller-answer", agrees=True))
    body = {"version": 2, "approval_id": numbers.approval(first, second, change)}
    path = f"/recipient-phone-changes/{change['id']}/start"
    with ThreadPoolExecutor(2) as pool:
        codes = list(
            pool.map(lambda one: one.send("POST", path, body).status_code, [first, second])
        )
    assert sorted(codes) == [200, 409]
    numbers.post.work()
    assert len(numbers.post.to(OLD)) == 1


def test_an_objection_and_the_end_of_the_wait_at_once(trip, numbers, waiting, buyer) -> None:
    """Either it was stopped and the new number has nothing, or it was too late."""
    page = buyer(waiting)
    change = numbers.started(waiting)
    numbers.post.arrive()
    trip.clock.advance(WAIT)
    with ThreadPoolExecutor(2) as pool:
        stopped = pool.submit(page.send, "POST", "/number-change/stop", {})
        pool.submit(numbers.post.let_numbers_go_on).result()
        was_stopped = stopped.result().is_success
    numbers.post.work()
    assert numbers.status(change) == ("objected" if was_stopped else "done")
    assert bool(numbers.post.to(NEW)) is not was_stopped


def test_a_seller_can_still_say_no_after_their_yes(trip, numbers, waiting) -> None:
    """Their account was used by somebody else for an hour."""
    change = numbers.started(waiting)
    done(numbers.step(numbers.seller, change, "seller-answer", agrees=False))
    assert numbers.status(change) == "objected"


def test_a_message_to_a_number_that_is_not_there_is_nobodys_task(trip, numbers, waiting) -> None:
    numbers.post.arrive()
    numbers.started(waiting)
    for provider in (numbers.post.one, numbers.post.two):
        for message in [one for one in provider.taken if one.to.endswith(OLD)]:
            numbers.post.report(provider, message.reference, Failure.WRONG_NUMBER)
        numbers.post.work()
    path = f"/custody-exceptions?parcel_id={waiting}&status=open"
    assert done(numbers.person().get(path))["items"] == []


# Our staff write that the recipient has it


def test_the_earlier_number_hears_it_too_when_we_write_that_they_have_it(
    trip, desk, numbers, waiting
) -> None:
    numbers.started(waiting)
    numbers.post.arrive()
    numbers.post.after(minutes=121)
    numbers.post.let_numbers_go_on()
    numbers.post.clear()
    has_it = HolderRef(kind="RECIPIENT", id=waiting)
    done(desk.correct(waiting, has_it, recipient_agrees=True))
    numbers.post.work()
    for digits in (OLD, NEW):
        [told] = numbers.post.to(digits)
        assert "our staff wrote that you have parcel" in told
    rows = numbers.post.rows(
        numbers.person(),
        f"/parcels/{waiting}/messages",
        lambda row: row["kind"] == "we_wrote_you_have_it",
    )
    whose = {row["attempts"][0]["sent_to"] for row in rows}
    assert whose == {"recipient", "earlier_recipient"}


# The seller corrects it while a rider without network has the parcel already


def corrected_by_the_seller(trip, numbers, parcel, number=NEW_NUMBER):
    phone = {"number": number, "confirmation": number}
    version = trip.road.parcel(parcel)["version"]
    path = f"/parcels/{parcel}/recipient-phone"
    return done(numbers.seller.send("POST", path, {"version": version, "phone": phone}))


def taken_without_network(trip, parcel) -> None:
    trip.road.assign(parcel, trip.rider)
    trip.rider.fetch()
    code = trip.road.code(parcel, "collect")
    assert trip.rider.enter(parcel, code).outcome == "ACCEPTED"


def goes_on(trip, numbers, parcel) -> None:
    trip.hub_desk.take(parcel, trip.rider.holder)
    trip.hub_desk.sync()
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    numbers.post.work()


def test_a_correction_after_it_left_waits_for_our_staff(trip, numbers) -> None:
    parcel = trip.book()
    taken_without_network(trip, parcel)
    trip.clock.advance(timedelta(minutes=20))
    corrected_by_the_seller(trip, numbers, parcel)
    trip.clock.advance(timedelta(minutes=20))
    assert trip.rider.sync()[-1] == ("APPLIED", None)
    goes_on(trip, numbers, parcel)
    assert trip.road.status(parcel) == "AT_POINT"
    for digits in (OLD, NEW):
        assert not any("code" in text for text in numbers.post.to(digits))

    first, second = numbers.person(), trip.support()
    task = f"/custody-exceptions?parcel_id={parcel}&status=open"
    assert [one["kind"] for one in done(first.get(task))["items"]] == ["number_change_asked"]
    [change] = done(first.get(f"/parcels/{parcel}/recipient-phone-changes"))["items"]
    assert (change["status"], change["alone"]) == ("written", True)
    assert change["late_at"]
    shown = done(first.get(f"/parcels/{parcel}/recipient-phone-changes/{change['id']}/numbers"))
    assert (shown["now"][-4:], shown["asked_for"][-4:]) == (OLD, NEW)

    agreed = numbers.approval(first, second, change)
    done(numbers.step(first, change, "start", approval_id=agreed))
    numbers.post.work()
    numbers.post.arrive()
    numbers.post.after(minutes=121)
    assert numbers.post.let_numbers_go_on() == 1
    assert numbers.code(parcel) in numbers.post.to(NEW)[-1]


def test_a_late_correction_that_is_not_right_ends_with_the_number_it_left_with(
    trip, numbers
) -> None:
    parcel = trip.book()
    taken_without_network(trip, parcel)
    trip.clock.advance(timedelta(minutes=20))
    corrected_by_the_seller(trip, numbers, parcel, "0733001111")
    trip.clock.advance(timedelta(minutes=1))
    corrected_by_the_seller(trip, numbers, parcel)
    trip.rider.sync()
    goes_on(trip, numbers, parcel)
    person = numbers.person()
    changes = done(person.get(f"/parcels/{parcel}/recipient-phone-changes"))["items"]
    [change] = [one for one in changes if one["status"] == "written"]
    done(numbers.step(person, change, "stop", note="The buyer called from the old one"))
    numbers.post.work()
    assert numbers.code(parcel) in numbers.post.to(OLD)[-1]
    assert numbers.post.to(NEW) == []
    assert not any("code" in text for text in numbers.post.to("1111"))


def test_a_correction_while_the_rider_stands_there_is_the_sellers_alone(trip, numbers) -> None:
    parcel = trip.book()
    taken_without_network(trip, parcel)
    trip.clock.advance(timedelta(minutes=4))
    corrected_by_the_seller(trip, numbers, parcel)
    trip.rider.sync()
    goes_on(trip, numbers, parcel)
    assert numbers.code(parcel) in numbers.post.to(NEW)[-1]


def test_a_number_that_was_put_back_needs_nobody(trip, numbers) -> None:
    parcel = trip.book()
    taken_without_network(trip, parcel)
    trip.clock.advance(timedelta(minutes=20))
    corrected_by_the_seller(trip, numbers, parcel)
    trip.clock.advance(timedelta(minutes=1))
    corrected_by_the_seller(trip, numbers, parcel, "0712345678")
    trip.rider.sync()
    goes_on(trip, numbers, parcel)
    assert numbers.code(parcel) in numbers.post.to(OLD)[-1]
