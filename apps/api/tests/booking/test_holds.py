"""A parcel that people stopped does not move, whatever a clock says, until two people end it."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.identity import Person, done, moment, refusal
from devdb.post import Post
from devdb.written import without_random

from app.features.identity.domain.notices import Notice
from app.features.parcels.consumers import recipient_consumers
from app.jobs import JOBS
from app.partners import PARCEL_PARTNERS
from app.shared.consumers import Consumers, Lane
from device_sim.payloads import HolderRef
from device_sim.requests import request_message
from worker.delivery import LaneWorker

SECOND = (403, "second_person_needed")
ON_HOLD = (409, "parcel_on_hold")
TAKER = {
    "officer_name": "Corporal Wanjiku Mwangi",
    "officer_number": "PF 88123",
    "station": "Kasarani",
    "paper": "warrant",
    "paper_number": "MISC 114/2026",
    "confirmed_by": "Inspector Barasa",
    "goods_list_reference": "Folder 7, sheet 2",
    "may_tell": True,
}


class News:
    """What recipients are told about the place where their parcel waits."""

    def __init__(self, trip):
        self.trip, self.sent = trip, []

    def place_news(self, news, *, event_id):
        self.sent.append(news)

    def deliver(self):
        transactions = self.trip.market.service.kernel.transactions
        consumers = Consumers(recipient_consumers(PARCEL_PARTNERS, lambda _: self))
        for lane in (Lane.DEFAULT, Lane.MESSAGE):
            worker = LaneWorker(transactions, consumers, self.trip.clock, lane=lane)
            while worker.deliver_next():
                pass
        news, self.sent = self.sent, []
        return news


class Holds:
    def __init__(self, trip, query) -> None:
        self.trip, self.query = trip, query
        self.first, self.second = trip.market.two_of_operations()
        self.support = trip.support()

    def ask(self, scope, subject=None, person=None, grounds="drugs"):
        body = {"scope": scope, "grounds": grounds, "note": "White powder in a sock"}
        if subject:
            body["subject_id"] = subject
        return (person or self.first).send("POST", "/holds", body)

    def step(self, person: Person, hold, name, **more):
        version = done(person.get(f"/holds/{hold['id']}"))["version"]
        body = {"version": version, "note": "Seen with my own eyes", **more}
        return person.send("POST", f"/holds/{hold['id']}/{name}", body)

    def on(self, scope, subject=None, *, tell=True):
        """Two people agreed."""
        asked = done(self.ask(scope, subject))
        held = done(self.step(self.second, asked, "agree"))
        if tell:
            self.trip.road.work()
        return held

    def lift(self, hold):
        done(self.step(self.first, hold, "ask-to-lift"))
        lifted = done(self.step(self.second, hold, "agree-way-out"))
        self.trip.road.work()
        return lifted

    def fresh(self):
        self.trip.sign_staff_in()
        for name in ("first", "second", "support"):
            setattr(self, name, self.trip.market.service.sign_in_again(getattr(self, name)))

    def after(self, **time):
        self.trip.clock.advance(timedelta(**time))
        self.fresh()

    def tasks(self):
        page = done(self.support.get("/custody-exceptions?kind=released_on_hold"))
        return [(item["parcel_id"], item["detail"]) for item in page["items"]]


@pytest.fixture
def holds(trip, query) -> Holds:
    return Holds(trip, query)


def last_day(trip, parcel):
    return moment(trip.road.parcel(parcel)["pickup_deadline"])


def test_nothing_happens_to_a_parcel_on_hold(trip, holds) -> None:
    parcel = trip.at_hub(trip.book())
    hold = done(holds.ask("parcel", parcel, holds.support))
    assert (hold["status"], hold["subject"]) == (
        "placed",
        trip.road.parcel(parcel)["tracking_number"],
    )
    version = trip.road.parcel(parcel)["version"]
    rider = {"version": version, "rider_id": trip.rider.holder.id}
    tries = [
        (trip.ask_back(parcel), ON_HOLD),
        (trip.ask_back(parcel, holds.support, staff_reason="SELLER_ASKED"), ON_HOLD),
        (trip.market.operations.send("POST", f"/parcels/{parcel}/rider", rider), ON_HOLD),
    ]
    for _ in range(2):
        for answer, expected in tries:
            assert refusal(answer) == expected
    here = {"version": version, "recipient_agreed": True}
    path = f"/parcels/{parcel}/collect-here"
    assert holds.support.send("POST", path, here).status_code == 409

    seen = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (seen["on_hold"], seen["can_request_return"], seen["status"]) == (True, False, "AT_HUB")


def test_a_seller_neither_cancels_nor_gives_a_parcel_on_hold(trip, holds) -> None:
    parcel = trip.book()
    trip.road.assign(parcel, trip.rider)
    trip.rider.fetch()
    assert trip.rider.holds_code_for(parcel)
    holds.on("parcel", parcel)
    trip.rider.fetch()
    assert not trip.rider.holds_code_for(parcel)
    cancel = {"version": trip.road.parcel(parcel)["version"], "reason": "OTHER"}
    for _ in range(2):
        assert refusal(trip.seller.send("POST", f"/parcels/{parcel}/cancel", cancel)) == ON_HOLD
    again = trip.seller.send("POST", f"/parcels/{parcel}/collect-code/resend")
    assert refusal(again) == ON_HOLD


def test_the_same_code_works_again_and_no_time_is_lost(trip, holds) -> None:
    news = News(trip)
    parcel = trip.at_point(trip.book())
    ends = last_day(trip, parcel)
    hold = holds.on("parcel", parcel, tell=False)
    [told] = news.deliver()
    assert told.collect_by is None
    trip.shop.fetch()
    assert not trip.shop.holds_code_for(parcel)

    holds.after(days=12)
    assert trip.expire() == 0
    assert trip.road.status(parcel) == "AT_POINT"

    asked = done(holds.step(holds.first, hold, "ask-to-lift"))
    assert asked["way_out"] == "lift"
    assert refusal(holds.step(holds.first, hold, "agree-way-out")) == SECOND
    done(holds.step(holds.second, hold, "agree-way-out"))
    assert trip.expire() == 0
    [back] = news.deliver()
    assert back.collect_by == last_day(trip, parcel) == ends + timedelta(days=12)

    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code_on_file(parcel, "handover"))
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    assert trip.road.status(parcel) == "DELIVERED"


def test_an_unspent_code_opens_after_the_hold(trip, holds) -> None:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    hold = holds.on("parcel", parcel)
    holds.lift(hold)
    trip.shop.fetch()
    trip.shop.enter(parcel, code)
    assert trip.shop.sync()[-1] == ("APPLIED", None)


def test_a_refused_parcel_on_hold_does_not_go_home_by_itself(trip, holds) -> None:
    post = Post(trip.market.service, trip.road.inbox)
    parcel = trip.at_point(trip.book())
    trip.shop.device.record_unchecked(
        "RECIPIENT_REFUSED", {"parcel_id": parcel, "reason": "NOT_ORDERED"}
    )
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    post.work()
    post.arrive()
    hold = holds.on("parcel", parcel)
    for job in JOBS:
        job.run(trip.market.service.kernel.transactions, trip.clock)
    holds.after(days=30)
    for job in JOBS:
        job.run(trip.market.service.kernel.transactions, trip.clock)
    assert trip.road.status(parcel) == "EXPIRED"
    assert done(holds.support.get("/custody-exceptions?kind=standing_still"))["items"] == []

    holds.lift(hold)
    [back] = [job for job in JOBS if job.name == "parcels.send_refused_back"]
    assert back.run(trip.market.service.kernel.transactions, trip.clock) == 1


def test_what_an_offline_phone_gave_out_stands_and_somebody_goes_after_it(trip, holds) -> None:
    late, early = trip.at_point(trip.book()), trip.at_point(trip.book())
    codes = {parcel: trip.road.code(parcel, "handover") for parcel in (late, early)}
    trip.shop.enter(early, codes[early])
    trip.clock.advance(timedelta(minutes=5))
    holds.on("place", trip.point)
    trip.clock.advance(timedelta(minutes=5))
    trip.shop.enter(late, codes[late])
    assert set(trip.shop.sync()) == {("APPLIED", None)}
    assert trip.road.status(late) == trip.road.status(early) == "DELIVERED"
    assert sorted(holds.tasks()) == sorted([(late, "AFTER_THE_HOLD"), (early, "BEFORE_THE_HOLD")])
    assert what_the_phone_hears(trip) == [False, True]

    [task] = [
        item
        for item in done(holds.support.get("/custody-exceptions?kind=released_on_hold"))["items"]
        if item["parcel_id"] == late
    ]
    said = {"version": task["version"], "ruling": "noted", "resolution": "They have it"}
    path = f"/custody-exceptions/{task['id']}/resolve"
    done(holds.support.send("POST", path, said))
    assert what_the_phone_hears(trip) == [False, False]


def what_the_phone_hears(trip) -> list[bool]:
    """Of the last two parcels that the shop gave out, whether they had been stopped."""
    phone = trip.shop
    asked = {"device_id": phone.id, "log_of": phone.id, "changed_since_ms": None, "after": 0}
    body = json.dumps(asked).encode()
    headers = {
        "Content-Type": "application/json",
        "Device-Signature": phone.device.signing_key.sign(request_message("outcomes", body)),
    }
    answer = trip.market.service.client.post("/device-outcomes", content=body, headers=headers)
    assert "hold" not in answer.text
    return [one["left_while_stopped"] for one in done(answer)["results"]][-2:]


def test_support_does_not_write_a_parcel_on_hold_off(trip, holds, desk) -> None:
    parcel = trip.at_point(trip.book())
    holds.on("parcel", parcel)
    writer, agrees = desk.person(), desk.person()
    gone = HolderRef(kind="RECIPIENT", id=parcel)
    written = done(desk.write(writer, parcel, gone, recipient_agrees=True))
    approval = desk.approval(writer, agrees, "correct_holder", written["id"])
    body = {"version": written["version"], "approval_id": approval}
    path = f"/custody-corrections/{written['id']}/apply"
    for _ in range(2):
        assert writer.send("POST", path, body).status_code == 409
    assert trip.road.status(parcel) == "AT_POINT"


def test_what_stops_more_than_one_parcel_takes_two_first(trip, holds) -> None:
    parcel = trip.at_hub(trip.book())
    seller = trip.seller.organisation_id
    asked = done(holds.ask("seller", seller, holds.support, "fraud"))
    assert (asked["status"], asked["subject"]) == ("asked", "Mama Mboga")
    assert trip.road.parcel(parcel)["on_hold"] is False
    assert refusal(holds.ask("seller", seller)) == (409, "already_on_hold")
    assert refusal(holds.step(holds.support, asked, "agree"))[0] == 403
    other = trip.support()
    assert refusal(holds.step(other, asked, "agree")) == (403, "missing_permission")

    done(holds.step(holds.second, asked, "agree"))
    assert trip.road.parcel(parcel)["on_hold"] is True
    body = trip.market.to_point(trip.seller, trip.point)
    refused = trip.seller.send("POST", "/parcels", body)
    assert refusal(refused) == (409, "seller_not_active")
    for text in (refused.text, trip.seller.get(f"/parcels/{parcel}").text):
        assert "fraud" not in text
        assert "we hold" not in text.lower()
    elsewhere = trip.market.seller("Duka la Pili")
    done(elsewhere.send("POST", "/parcels", trip.market.to_point(elsewhere, trip.point)))


def test_everything_can_be_stopped_at_once_and_goes_on(trip, holds) -> None:
    parcel = trip.at_point(trip.book())
    hold = holds.on("everything")
    trip.shop.fetch()
    assert not trip.shop.holds_code_for(parcel)
    assert refusal(trip.ask_back(parcel))[0] == 409
    covering = done(holds.support.get(f"/holds?parcel_id={parcel}"))["items"]
    assert [item["scope"] for item in covering] == ["everything"]
    holds.lift(hold)
    trip.shop.fetch()
    assert trip.shop.holds_code_for(parcel)
    assert trip.road.parcel(parcel)["on_hold"] is False


def test_one_person_does_not_stop_a_parcel_and_let_it_go_again(trip, holds) -> None:
    parcel = trip.at_hub(trip.book())
    hold = done(holds.ask("parcel", parcel, holds.support))
    assert refusal(holds.step(holds.support, hold, "agree")) == SECOND
    assert refusal(holds.step(holds.support, hold, "decline")) == SECOND
    assert refusal(holds.step(holds.support, hold, "ask-to-lift")) == (409, "hold_status")
    assert refusal(holds.step(holds.support, hold, "agree-way-out"))[0] == 403
    done(holds.step(holds.first, hold, "decline"))
    assert trip.road.parcel(parcel)["on_hold"] is False


def test_it_is_lifted_by_somebody_of_operations_who_signed_in_just_now(trip, holds) -> None:
    hold = holds.on("parcel", trip.at_hub(trip.book()))
    done(holds.step(holds.support, hold, "ask-to-lift"))
    assert refusal(holds.step(holds.first, hold, "ask-to-lift")) == (409, "way_out_already_asked")
    trip.clock.advance(timedelta(minutes=16))
    stale = holds.step(holds.second, hold, "agree-way-out")
    assert refusal(stale) == (403, "proof_needed")
    holds.fresh()
    done(holds.step(holds.first, hold, "take-back"))
    assert refusal(holds.step(holds.second, hold, "agree-way-out")) == (409, "nothing_asked")
    holds.lift(hold)


def test_two_who_lift_and_hand_over_at_once_do_one_of_them(trip, holds) -> None:
    hold = holds.on("parcel", trip.at_hub(trip.book()))
    done(holds.step(holds.support, hold, "ask-to-lift"))
    version = done(holds.first.get(f"/holds/{hold['id']}"))["version"]
    body = {"version": version, "note": "Agreed by phone"}
    path = f"/holds/{hold['id']}/agree-way-out"
    with ThreadPoolExecutor(2) as pool:
        people = (holds.first, holds.second)
        codes = list(pool.map(lambda one: one.send("POST", path, body).status_code, people))
    assert sorted(codes) == [200, 409]


@pytest.mark.parametrize(
    ("without", "code"),
    [
        ({"paper": "none"}, "paper_needed"),
        ({"paper_number": None}, "paper_needed"),
        ({"confirmed_by": None}, "station_not_asked"),
    ],
)
def test_an_officer_without_a_paper_or_a_station_gets_nothing(trip, holds, without, code) -> None:
    parcel = trip.at_hub(trip.book())
    hold = holds.on("parcel", parcel)
    for _ in range(2):
        asked = holds.step(holds.support, hold, "ask-to-hand-over", **TAKER | without)
        assert refusal(asked) == (422, code)
    assert refusal(holds.step(holds.second, hold, "agree-way-out")) == (409, "nothing_asked")
    assert trip.road.status(parcel) == "AT_HUB"


def test_an_authority_takes_one_parcel_with_two_names(trip, holds, query) -> None:
    parcel = trip.at_point(trip.book())
    code = trip.road.code(parcel, "handover")
    hold = holds.on("parcel", parcel)
    done(holds.step(holds.support, hold, "ask-to-hand-over", **TAKER))
    assert trip.road.status(parcel) == "AT_POINT"
    given = done(holds.step(holds.second, hold, "agree-way-out"))
    assert (given["status"], given["authority"]["officer_number"]) == ("closed", "PF 88123")
    trip.road.work()
    seen = done(trip.seller.get(f"/parcels/{parcel}"))
    assert (seen["status"], seen["on_hold"]) == ("SEIZED", False)
    assert trip.market.reserved(trip.point) == 0
    held = query(
        f"SELECT count(*) FROM capacity_hold WHERE parcel_id = '{parcel}'"  # noqa: S608
        " AND released_at IS NULL"
    )
    assert held == [(0,)]
    trail = query("SELECT snapshot::text FROM audit_entry") + query(
        "SELECT payload::text FROM outbox"
    )
    trail += query("SELECT coalesce(response::text, '') FROM idempotency_record")
    for private in ("Wanjiku", "88123", "114/2026", "Barasa", "powder", "own eyes"):
        assert not any(private in without_random(kept) for (kept,) in trail), private

    trip.shop.enter(parcel, code)
    assert trip.shop.sync()[-1][0] != "APPLIED"


def test_until_they_may_know_both_sides_see_only_that_it_does_not_move(trip, holds) -> None:
    parcel = trip.at_point(trip.book())
    hold = holds.on("parcel", parcel)
    before = done(trip.seller.get(f"/parcels/{parcel}"))
    done(holds.step(holds.support, hold, "ask-to-hand-over", **TAKER | {"may_tell": False}))
    given = done(holds.step(holds.second, hold, "agree-way-out"))
    assert given["status"] == "handed_over"
    after = done(trip.seller.get(f"/parcels/{parcel}"))
    assert after | {"as_of": 0} == before | {"as_of": 0}
    for name in ("ask-to-lift", "take-back"):
        assert refusal(holds.step(holds.first, hold, name)) == (409, "hold_status")
    assert refusal(holds.step(holds.support, hold, "tell"))[0] == 403
    done(holds.step(holds.first, hold, "tell"))
    assert done(trip.seller.get(f"/parcels/{parcel}"))["status"] == "SEIZED"


def test_a_late_phone_does_not_keep_a_secret_hold_open_for_ever(trip, holds) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.clock.advance(timedelta(minutes=1))
    hold = holds.on("parcel", parcel)
    done(holds.step(holds.support, hold, "ask-to-hand-over", **TAKER | {"may_tell": False}))
    done(holds.step(holds.second, hold, "agree-way-out"))
    assert trip.shop.sync()[-1] == ("APPLIED", None)
    assert holds.tasks() == [(parcel, "BEFORE_THE_HOLD")]
    assert done(holds.step(holds.first, hold, "tell"))["status"] == "closed"
    assert trip.road.status(parcel) == "DELIVERED"


def test_what_was_taken_by_force_is_written_down_as_that(trip, holds) -> None:
    parcel = trip.at_hub(trip.book())
    hold = holds.on("parcel", parcel)
    forced = {"paper": "none", "paper_number": None, "confirmed_by": None}
    forced["taken_against_our_will"] = True
    done(holds.step(holds.support, hold, "ask-to-hand-over", **TAKER | forced))
    given = done(holds.step(holds.second, hold, "agree-way-out"))
    assert given["authority"]["taken_against_our_will"] is True
    assert trip.road.status(parcel) == "SEIZED"


def test_what_is_not_with_us_is_not_handed_over(trip, holds) -> None:
    parcel = trip.book()
    hold = holds.on("parcel", parcel)
    asked = holds.step(holds.support, hold, "ask-to-hand-over", **TAKER)
    assert refusal(asked) == (409, "parcel_not_with_us")
    seller = holds.on("seller", trip.market.seller("Duka la Pili").organisation_id)
    asked = holds.step(holds.support, seller, "ask-to-hand-over", **TAKER)
    assert refusal(asked) == (409, "one_parcel_at_a_time")


def test_nobody_is_left_to_forget_a_hold(trip, holds) -> None:
    [chase] = [job for job in JOBS if job.name == "holds.chase"]

    def told():
        run = chase.run(trip.market.service.kernel.transactions, trip.clock)
        trip.road.work()
        trip.market.service.deliver_codes()
        heard = [to for to, kind in trip.market.service.phone.notices if kind is NOTICE]
        trip.market.service.phone.notices.clear()
        return run, holds.first.phone in heard

    hold = done(holds.ask("parcel", trip.at_hub(trip.book()), holds.support))
    assert told() == (0, False)
    holds.after(hours=4)
    assert told() == (1, True)
    assert told() == (0, False)
    overdue = done(holds.first.get("/holds?state=overdue"))["items"]
    assert [item["id"] for item in overdue] == [hold["id"]]
    done(holds.step(holds.first, hold, "agree"))
    holds.after(hours=23)
    assert told() == (0, False)
    holds.after(hours=1)
    assert told() == (1, True)
    done(holds.step(holds.support, hold, "review"))
    assert done(holds.first.get("/holds?state=overdue"))["items"] == []
    assert trip.road.parcel(hold["subject_id"])["on_hold"] is True
    steps = [note["step"] for note in done(holds.first.get(f"/holds/{hold['id']}"))["notes"]]
    assert steps == ["placed", "agreed", "reviewed"]


NOTICE = Notice.HOLD_OVERDUE


def test_a_request_nobody_agreed_to_makes_room_for_a_new_one(trip, holds) -> None:
    seller = trip.seller.organisation_id
    asked = done(holds.ask("seller", seller))
    holds.after(hours=72)
    assert refusal(holds.step(holds.second, asked, "agree")) == (409, "approval_expired")
    done(holds.ask("seller", seller))
    assert done(holds.first.get(f"/holds/{asked['id']}"))["status"] == "declined"


def test_a_hold_asked_for_by_somebody_who_left_is_not_agreed_to(trip, holds) -> None:
    asked = done(holds.ask("seller", trip.seller.organisation_id, holds.support))
    admin = trip.market.service.sign_in_again(trip.market.admin)
    members = done(admin.get(f"{admin.members}?limit=100"))["items"]
    [gone] = [one for one in members if one["phone"] == holds.support.phone]
    path = f"{admin.members}/{gone['id']}/remove"
    done(admin.send("POST", path, {"version": gone["version"]}))
    assert refusal(holds.step(holds.second, asked, "agree")) == (409, "asker_left")


def test_nobody_lets_their_own_parcel_go(trip, holds) -> None:
    number = {"number": holds.second.phone, "confirmation": holds.second.phone}
    parcel = trip.at_hub(trip.book(recipient={"name": "Me Myself", "phone": number}))
    own = (403, "own_parcel")
    hold = holds.on("parcel", parcel)
    assert refusal(holds.step(holds.second, hold, "ask-to-lift")) == own
    assert refusal(holds.step(holds.second, hold, "ask-to-hand-over", **TAKER)) == own
    done(holds.step(holds.support, hold, "ask-to-lift"))
    assert refusal(holds.step(holds.second, hold, "agree-way-out")) == own
    done(holds.step(holds.first, hold, "agree-way-out"))


def test_what_cannot_be_held(trip, holds) -> None:
    assert refusal(holds.ask("parcel", str(uuid4()))) == (404, "subject_not_found")
    assert refusal(holds.ask("seller", trip.point)) == (404, "subject_not_found")
    assert refusal(holds.ask("everything", trip.point)) == (422, "subject_needed")
    assert refusal(holds.ask("parcel")) == (422, "subject_needed")
    parcel = trip.at_hub(trip.book())
    trip.road.work()
    for person in (trip.seller, trip.market.service.join(trip.market.admin, "finance")):
        assert holds.ask("parcel", parcel, person).status_code == 403
        assert person.get("/holds").status_code == 403


def test_days_under_two_holds_are_given_back_once(trip, holds) -> None:
    parcel = trip.at_point(trip.book())
    ends = last_day(trip, parcel)
    first = holds.on("parcel", parcel)
    holds.after(days=3)
    second = holds.on("seller", trip.seller.organisation_id)
    holds.after(days=3)
    holds.lift(first)
    assert last_day(trip, parcel) - ends == timedelta(days=3)
    holds.after(days=3)
    holds.lift(second)
    assert last_day(trip, parcel) - ends == timedelta(days=9)


def test_a_hold_during_a_hold_ends_when_both_have(trip, holds) -> None:
    parcel = trip.at_point(trip.book())
    one, all_theirs = holds.on("parcel", parcel), holds.on("seller", trip.seller.organisation_id)
    holds.lift(one)
    assert trip.road.parcel(parcel)["on_hold"] is True
    holds.after(days=20)
    assert trip.expire() == 0
    holds.lift(all_theirs)
    assert trip.expire() == 0
    assert trip.road.status(parcel) == "AT_POINT"
