"""Messages about parcels, from the event that causes them to the report that they arrived."""

import json
import re
from datetime import timedelta

import pytest
from devdb.identity import done, refusal
from devdb.post import REPORT_SECRET, Post

from app.features.messages.domain.failure import Failure
from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.message import Accepted, NoAnswer, Refused, Report
from app.features.messages.ports import Preference

BUYER = "5678"
STATUS = "SELECT kind, status FROM message ORDER BY created_at, kind"


@pytest.fixture
def post(trip) -> Post:
    """The road's own worker sends real messages as well."""
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    trip.market.set("messages.support_phone", "0712 000 999")
    return post


def statuses(query, kind: str) -> list[str]:
    return [row[0] for row in query(f"SELECT status FROM message WHERE kind = '{kind}'")]  # noqa: S608


def test_the_buyer_hears_first_that_it_comes_and_then_that_it_is_there(trip, post, query) -> None:
    parcel = trip.book()
    assert post.to(BUYER) == []

    trip.at_hub(parcel)
    [coming] = post.to(BUYER)
    assert "is on its way" in coming

    to_the_shop(trip, parcel)
    [_, there] = post.to(BUYER)
    code = trip.road.inbox.codes(parcel, "handover")[-1]
    assert there.startswith("Mama Mboga: parcel ")
    assert code in there
    assert "KES" not in there
    assert "http" not in there
    assert code not in coming


def to_the_shop(trip, parcel) -> None:
    trip.clock.advance(timedelta(minutes=1))
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()


@pytest.fixture
def waiting(trip, post) -> str:
    """At the shop, the buyer was written to, and only that message is left in the lists."""
    parcel = trip.at_hub(trip.book())
    post.clear()
    to_the_shop(trip, parcel)
    return parcel


def the_code(trip, parcel) -> str:
    return trip.road.inbox.codes(parcel, "handover")[-1]


def test_the_code_is_never_kept_logged_or_shown(trip, post, waiting, query, caplog) -> None:
    caplog.set_level("DEBUG")
    post.after(seconds=90)
    post.arrive()
    code = the_code(trip, waiting)
    assert code in post.one.texts[0]
    support = trip.support()
    shown = json.dumps(post.rows(support, f"/parcels/{waiting}/messages"))
    kept = str(
        [
            query(f"SELECT * FROM {table}")  # noqa: S608
            for table in ("message", "message_attempt", "outbox", "audit_entry")
        ]
    )
    for text in (shown, kept, caplog.text, repr(post.taken)):
        assert code not in text
        assert "712345678" not in text
    assert query(
        "SELECT count(*) FROM message WHERE text IS NOT NULL AND grant_id IS NOT NULL"
    ) == [(0,)]


def test_without_a_report_the_second_provider_sends_the_same_code_once(
    trip, post, waiting, query
) -> None:
    assert (len(post.one.taken), len(post.two.taken)) == (1, 0)
    post.after(seconds=89)
    assert post.two.taken == []
    post.after(seconds=1)
    assert post.two.texts == post.one.texts
    post.after(minutes=30)
    assert (len(post.one.taken), len(post.two.taken)) == (1, 1)
    assert statuses(query, "code_at_shop") == ["unknown"]


def test_a_report_in_time_keeps_the_second_provider_out_of_it(trip, post, waiting, query) -> None:
    post.arrive()
    post.after(hours=2)
    assert post.two.taken == []
    assert statuses(query, "code_at_shop") == ["delivered"]


@pytest.mark.parametrize(
    "answer",
    [
        NoAnswer(),
        Refused(Failure.NO_CREDIT),
        Refused(Failure.WRONG_NUMBER),
        Refused(Failure.UNREACHABLE),
    ],
)
def test_when_the_first_does_not_take_it_the_second_has_it_at_once(
    trip, post, query, answer
) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    post.one.always = answer
    to_the_shop(trip, parcel)
    [message] = post.two.taken
    assert the_code(trip, parcel) in message.text
    post.arrive(post.two)
    assert statuses(query, "code_at_shop") == ["delivered"]


def test_a_failure_that_is_reported_does_not_wait_for_the_deadline(trip, post, waiting) -> None:
    post.report(post.one, post.one.taken[0].reference, Failure.NOT_SAID)
    post.work()
    assert post.two.texts == post.one.texts


def test_the_report_can_come_before_the_answer(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()

    def quick(sms) -> Accepted:
        post.report(post.one, "one-99")
        return Accepted("ignored")

    post.one._numbers = iter([99])
    post.one.script = [quick]
    to_the_shop(trip, parcel)
    assert post.one.taken[0].reference == "one-99"
    assert statuses(query, "code_at_shop") == ["delivered"]
    assert query("SELECT count(*) FROM message_early_report") == [(0,)]
    post.after(minutes=5)
    assert post.two.taken == []


def test_a_provider_that_gives_two_messages_one_name_loses_only_the_reports(
    trip, post, query
) -> None:
    parcel = trip.at_hub(trip.book())
    used = post.one.taken[0].reference
    post.one._numbers = iter([int(used.removeprefix("one-"))])
    to_the_shop(trip, parcel)
    assert statuses(query, "code_at_shop") == ["accepted"]
    post.after(seconds=90)
    assert the_code(trip, parcel) in post.two.texts[-1]


def test_reports_twice_and_out_of_order_change_nothing(trip, post, waiting, query, rows) -> None:
    [first] = post.one.taken
    assert post.report(post.one, first.reference, Failure.PHONE_OFF)
    assert post.report(post.one, first.reference)
    before = rows("outbox"), query("SELECT version FROM message ORDER BY id")
    assert not post.report(post.one, first.reference)
    assert not post.report(post.one, first.reference, Failure.PHONE_OFF)
    assert (rows("outbox"), query("SELECT version FROM message ORDER BY id")) == before
    post.after(minutes=5)
    assert post.two.taken == []


def test_a_provider_that_can_be_asked_is_asked_before_another_sends(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    post.providers.reverse()
    post.clear()
    to_the_shop(trip, parcel)
    [message] = post.two.taken
    post.two.known[message.reference] = Report(message.reference)
    post.after(seconds=90)
    assert post.two.asked == 1
    assert post.one.taken == []
    assert statuses(query, "code_at_shop") == ["delivered"]


def test_a_code_nobody_confirmed_becomes_a_task_with_a_last_moment(trip, post, waiting) -> None:
    post.after(seconds=90)
    post.after(seconds=90)
    post.after(seconds=1)
    [task] = trip.road.exceptions(trip.support(), waiting)
    assert (task["kind"], task["detail"]) == ("message_not_delivered", "code_at_shop")
    assert task["due_at"] is not None

    post.arrive(post.two)
    trip.clock.advance(timedelta(minutes=1))
    trip.road.run_job("custody.watch_parcels")
    [task] = trip.road.exceptions(trip.support(), waiting)
    assert (task["status"], task["ruling"]) == ("resolved", "settled")


def test_a_wrong_number_becomes_a_task_at_once_and_nobody_is_flooded(trip, post) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    post.one.always = post.two.always = Refused(Failure.WRONG_NUMBER)
    to_the_shop(trip, parcel)
    calls = post.one.calls, post.two.calls
    post.after(days=1)
    assert (post.one.calls, post.two.calls) == calls
    trip.sign_staff_in()
    kinds = [task["kind"] for task in trip.road.exceptions(trip.support(), parcel)]
    assert kinds == ["message_not_delivered"]


def test_both_down_for_a_day_is_an_alarm_and_costs_the_buyer_no_time(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    post.one.always = post.two.always = Refused(Failure.UNREACHABLE)
    to_the_shop(trip, parcel)
    deadline = trip.road.parcel(parcel)["pickup_deadline"]
    for _ in range(10):
        post.after(minutes=1)
    assert post.run("watch") == 1
    assert post.run("watch") == 0
    summary = done(trip.support().get("/messages/summary"))
    assert summary["nothing_gets_out_since"] is not None
    for _ in range(46):
        post.after(minutes=30)
    trip.sign_staff_in()
    assert post.one.calls < 200
    assert statuses(query, "code_at_shop") == ["waiting"]
    trip.clock.advance(timedelta(hours=26))
    trip.sign_staff_in()
    assert trip.expire() == 0
    assert trip.road.status(parcel) == "AT_POINT"

    post.one.always = post.two.always = None
    post.after(minutes=5)
    post.arrive()
    assert the_code(trip, parcel) in post.taken[0].text
    assert post.run("watch") == 1
    trip.sign_staff_in()
    assert done(trip.support().get("/messages/summary"))["nothing_gets_out_since"] is None
    assert trip.road.parcel(parcel)["pickup_deadline"] > deadline


def test_a_code_that_was_replaced_while_it_waited_is_not_sent(trip, post) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    post.one.always = post.two.always = Refused(Failure.UNREACHABLE)
    to_the_shop(trip, parcel)
    old = the_code(trip, parcel)
    support = trip.support()
    grants = done(support.get(f"/parcels/{parcel}/access-grants"))["items"]
    [live] = [grant for grant in grants if grant["purpose"] == "handover"]
    body = {"version": live["version"], "reason": "seen_by_others"}
    done(support.send("POST", f"/access-grants/{live['id']}/replace", body))
    post.work()
    post.one.always = post.two.always = None
    post.after(minutes=6)
    [message] = post.taken
    assert the_code(trip, parcel) in message.text
    assert old not in message.text


def test_nothing_is_sent_about_a_parcel_that_ended_meanwhile(trip, post, query) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    post.one.always = post.two.always = Refused(Failure.UNREACHABLE)
    to_the_shop(trip, parcel)
    trip.shop.fetch()
    trip.shop.enter(parcel, the_code(trip, parcel))
    trip.shop.sync()
    assert trip.road.status(parcel) == "DELIVERED"
    post.one.always = post.two.always = None
    post.after(minutes=10)
    assert post.taken == []
    assert statuses(query, "code_at_shop") == ["withdrawn"]


def test_duplicate_event_sends_once(trip, post, waiting, database, query) -> None:
    """As after a crash, when the worker takes every event once more."""
    post.arrive()
    before = len(post.taken), query("SELECT count(*) FROM message")
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(
            "UPDATE outbox SET done_at = NULL, window_attempts = 0"
            " WHERE subject_kind IN ('parcel', 'access_grant', 'message')"
        )
    post.work()
    assert (len(post.taken), query("SELECT count(*) FROM message")) == before


def test_a_code_sent_again_is_the_same_code_and_twice_at_once_is_one(trip, post, waiting) -> None:
    post.arrive()
    support = trip.support()
    [grant] = [
        item
        for item in done(support.get(f"/parcels/{waiting}/access-grants"))["items"]
        if item["purpose"] == "handover"
    ]

    def again() -> None:
        body = {"reason": "not_received"}
        done(support.send("POST", f"/access-grants/{grant['id']}/resend", body))
        post.work()

    again()
    assert len(post.to(BUYER)) == 1
    trip.clock.advance(timedelta(minutes=3))
    again()
    again()
    assert len(post.to(BUYER)) == 2
    assert all(the_code(trip, waiting) in text for text in post.to(BUYER))


def test_a_silent_provider_loses_our_trust_and_goes_last(trip, post, query) -> None:
    trip.market.set("sellers.parcels_per_day", 100)
    trip.market.set("messages.report_minutes", 5)
    for _ in range(9):
        trip.at_hub(trip.book())
    post.after(hours=1)
    post.arrive(post.two)
    silent = done(trip.support().get("/messages/summary"))["routes"][0]
    assert (silent["provider"], silent["is_distrusted"]) == ("one", True)
    post.clear()
    trip.at_hub(trip.book())
    assert post.one.taken == []
    assert len(post.two.taken) == 2


def hook(client, provider: str, body: bytes, secret: str = REPORT_SECRET):
    return client.post(f"/message-reports/{provider}/{secret}", content=body)


def test_a_report_comes_in_only_under_the_secret_address(trip, post, waiting, query) -> None:
    client, [message] = trip.market.service.client, post.one.taken
    body = message.reference.encode()
    for provider, secret in [("one", "x" * 40), ("nobody", REPORT_SECRET), ("one", "é")]:
        assert refusal(hook(client, provider, body, secret)) == (404, "not_found")
    assert statuses(query, "code_at_shop") == ["accepted"]
    assert done(hook(client, "one", body)) == {"taken": 1}
    assert done(hook(client, "one", body)) == {"taken": 1}
    assert statuses(query, "code_at_shop") == ["delivered"]


def test_the_worst_a_forged_report_can_do_is_one_more_message(trip, post, waiting) -> None:
    client, [message] = trip.market.service.client, post.one.taken
    for _ in range(5):
        hook(client, "one", f"{message.reference} not_said".encode())
        hook(client, "two", message.reference.encode())
        post.work()
    assert len(post.taken) == 2
    assert refusal(hook(client, "one", b"\n"))[0] == 422
    assert hook(client, "one", b"x" * (128 * 1024 + 1)).status_code == 413


def test_strangers_who_guess_the_address_are_slowed_down(trip, post) -> None:
    trip.market.with_real_limits()
    client = trip.market.service.client
    codes = [hook(client, "one", b"x", f"{number:040d}").status_code for number in range(70)]
    assert codes[0] == 404
    assert codes[-1] == 429


def test_staff_see_what_was_sent_and_each_look_is_recorded(trip, post, waiting, query) -> None:
    post.arrive()
    support = trip.support()
    [there, coming] = [
        item
        for item in post.rows(support, f"/parcels/{waiting}/messages")
        if item["audience"] == "recipient"
    ]
    assert (there["kind"], there["text"], there["status"]) == ("code_at_shop", None, "delivered")
    assert "is on its way" in coming["text"]
    [attempt] = there["attempts"]
    assert (attempt["provider"], attempt["sent_to"]) == ("one", "recipient")
    assert query("SELECT count(*) FROM audit_entry WHERE action = 'messages.listed'") == [(1,)]
    for path in (f"/parcels/{waiting}/messages", "/messages", "/messages/summary"):
        assert trip.seller.get(path).status_code == 403
    page = done(support.get("/messages?limit=1"))
    assert len(page["items"]) == 1
    assert page["next_cursor"]


UUID_OR_TIME = re.compile(r"[0-9a-f]{8}-|\d{4}-\d\d-\d\dT")


def everything_in(value) -> list[str]:
    if isinstance(value, dict):
        return [text for item in value.values() for text in everything_in(item)]
    if isinstance(value, list):
        return [text for item in value for text in everything_in(item)]
    return [str(value)]


def test_staff_read_whose_number_it_was_and_no_digit_of_it(trip, post, query) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_hub(trip.book(pay_on_delivery="1500"))
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(parcel, "0799 040 111")
    to_the_shop(trip, parcel)
    support = trip.support()
    listed = post.rows(support, f"/parcels/{parcel}/messages")
    told = {(item["kind"], attempt["sent_to"]) for item in listed for attempt in item["attempts"]}
    assert told == {
        ("code_for_pick_up", "seller"),
        ("coming", "earlier_recipient"),
        ("code_at_shop", "recipient"),
        ("pay_seller", "recipient"),
    }
    tasks = done(support.get("/custody-exceptions"))["items"]
    [(number,)] = query("SELECT tracking_number FROM parcel")
    grouped = f"{number[:4]} {number[4:8]} {number[8:]}"
    for page in (listed, post.rows(support), tasks):
        words = " ".join(text for text in everything_in(page) if not UUID_OR_TIME.match(text))
        words = words.replace(grouped, "").replace(number, "")
        assert not re.search(r"712345678|799040111|\b(?:5678|78|0111|11)\b", words)
        assert "ends_in" not in str(page)


def test_a_buyer_can_check_that_a_message_was_ours(trip, post, waiting) -> None:
    post.arrive()
    assert post.sent(waiting) == ["code_at_shop", "coming"]


def test_a_corrected_phone_is_shown_only_what_came_to_it(trip, post) -> None:
    parcel = trip.at_hub(trip.book())
    assert post.sent(parcel) == ["coming"]
    trip.clock.advance(timedelta(minutes=1))
    post.correct_phone(parcel, "0799 040 111")
    assert post.sent(parcel) == []
    to_the_shop(trip, parcel)
    assert post.sent(parcel) == ["code_at_shop"]


def test_a_parcel_number_and_digits_of_a_phone_open_nothing_here(trip, waiting) -> None:
    number = trip.road.parcel(waiting)["tracking_number"]
    key = {"tracking_number": number, "phone_ends_in": BUYER}
    service = trip.market.service
    wanted = {**key, "language": "sw", "stopped": []}
    assert service.send("POST", "/recipient/sent-messages", key).status_code == 404
    assert service.send("PUT", "/recipient/message-preferences", wanted).status_code == 404


def test_a_chosen_language_holds_for_every_later_message(trip, post) -> None:
    first = trip.at_hub(trip.book())
    assert post.choose(first, Language.SWAHILI) == Preference(Language.SWAHILI, frozenset())
    post.clear()
    to_the_shop(trip, first)
    [text] = post.to(BUYER)
    assert "kifurushi" in text


def test_who_stops_messages_still_gets_the_code(trip, post, query) -> None:
    first = trip.at_hub(trip.book())
    chosen = post.choose(first, Language.ENGLISH, Kind.COMING, Kind.CODE_AT_SHOP, Kind.LATE)
    assert chosen.stopped == {Kind.COMING, Kind.LATE}
    post.clear()
    parcel = trip.at_hub(trip.book())
    assert post.to(BUYER) == []
    to_the_shop(trip, parcel)
    [text] = post.to(BUYER)
    assert the_code(trip, parcel) in text


def test_the_pages_learn_how_to_reach_us_from_the_settings(trip, post) -> None:
    contact = done(trip.market.service.client.get("/recipient/contact"))
    assert contact["support_phone"] == "0712000999"
    assert (contact["opens_hour"], contact["closes_hour"]) == (8, 20)
    assert contact["sender_names"] == ["DUKA", "DUKA2"]


def test_a_number_that_changed_after_the_booking_gets_the_message(
    trip, post, query, database
) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE parcel SET recipient_phone = '+254799000111'")
    to_the_shop(trip, parcel)
    assert {message.to for message in post.taken} == {"+254799000111"}


def test_a_foreign_number_goes_to_the_provider_that_serves_it(trip, post, database) -> None:
    parcel = trip.at_hub(trip.book())
    post.clear()
    post.one.prefixes = ["+254"]
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute("UPDATE parcel SET recipient_phone = '+40712345678'")
    to_the_shop(trip, parcel)
    assert post.one.taken == []
    assert [message.to for message in post.two.taken] == ["+40712345678"]
    post.two.prefixes = ["+254"]
    to_be_told = trip.at_hub(trip.book())
    assert to_be_told


def test_messages_that_can_wait_do_not_wake_anybody(trip, post, query) -> None:
    trip.clock.advance(timedelta(hours=10))
    trip.sign_staff_in()
    trip.seller = trip.market.service.sign_in_again(trip.seller)
    parcel = trip.at_hub(trip.book())
    assert post.to(BUYER) == []
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    trip.shop.take(parcel, trip.rider.holder)
    trip.shop.sync()
    trip.road.work()
    assert len(post.to(BUYER)) == 1
    post.arrive()
    post.after(hours=11)
    assert len(post.to(BUYER)) == 1
    assert statuses(query, "coming") == ["withdrawn"]


def test_a_buyer_who_pays_there_is_told_the_amount_apart_from_the_code(trip, post) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_hub(trip.book(pay_on_delivery="1500"))
    post.clear()
    to_the_shop(trip, parcel)
    first, second = post.to(BUYER)
    code = the_code(trip, parcel)
    [priced] = [text for text in (first, second) if "KES 1,500" in text]
    [coded] = [text for text in (first, second) if code in text]
    assert priced != coded
