"""Something is wrong with a parcel. Its recipient says so without an account, has a number at
once, and hears from a person."""

import re
from base64 import b64decode, b64encode
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from devdb.identity import done, refusal
from devdb.photos import CAMERA, GIF, JPEG
from devdb.post import Post

from app.features.cases.wiring import case_jobs
from app.partners.cases import AroundCases
from app.shared.jobs import job_context

BUYER = "5678"
NEEDS_CHECK = (403, "phone_check_needed")
WORDS = "The box holds a brick.\nI want my dress."
EVIL = "<script>alert(1)</script> https://evil.example/pay \u202egnp.exe\x07"
KEPT_ELSEWHERE = (
    "SELECT snapshot::text FROM audit_entry",
    "SELECT fields::text FROM message",
    "SELECT response::text FROM idempotency_record",
    "SELECT payload::text FROM outbox",
)
REPORTS, ADDITIONS = "/reports", "/report/additions"


@pytest.fixture
def post(trip) -> Post:
    post = Post(trip.market.service, trip.road.inbox)
    trip.road._consumers = post.consumers
    return post


@pytest.fixture
def parcel(trip, post) -> str:
    parcel = trip.at_point(trip.book())
    post.arrive()
    post.clear()
    return parcel


@pytest.fixture
def holder(buyer, post):
    """A browser that typed the code we sent to the phone."""

    def new(parcel):
        opened = buyer(parcel)
        done(opened.send("POST", "/phone-checks", {"wish": "see"}))
        post.work()
        code = re.findall(r"type (\d{6}) on our page", post.to(BUYER)[-1])[0]
        done(opened.send("POST", "/phone-checks/answer", {"code": code}))
        return opened

    return new


@pytest.fixture
def support(trip):
    trip.sign_staff_in()
    return trip.support()


@pytest.fixture
def run_jobs(trip):
    def run() -> None:
        for job in case_jobs(trip.market.service.app.state.case_partners):
            job.run(trip.market.service.kernel.transactions, trip.clock)

    return run


def report(opened, kind="wrong_or_empty", words=WORDS, key=None, **more):
    return opened.send("POST", REPORTS, {"kind": kind, "words": words, **more}, key=key)


def mine(opened):
    return done(opened.send("GET", "/report"))


def photo(opened, content=JPEG):
    return opened.send("POST", "/photos", {"photo": b64encode(content).decode()})


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def case_of(support, parcel):
    [found] = done(support.get(f"/cases?parcel_id={parcel}"))["items"]
    return done(support.get(f"/cases/{found['id']}"))


def say(support, case, step, text="Which colour did you order?"):
    body = {"version": case["version"], "text": text}
    return support.send("POST", f"/cases/{case['id']}/{step}", body)


def tasks(support, parcel):
    found = done(support.get(f"/custody-exceptions?parcel_id={parcel}&kind=buyer_report"))["items"]
    return [(task["status"], task["detail"]) for task in found]


def test_a_number_at_once_a_time_for_an_answer_and_a_person_who_has_the_task(
    trip, post, parcel, buyer, support
) -> None:
    opened = buyer(parcel)
    assert done(opened.send("GET", REPORTS))["report"] is None
    assert done(opened.send("GET", "/parcel"))["has_report"] is False
    assert done(report(opened)) == {"done": True}
    known = done(opened.send("GET", REPORTS))["report"]
    assert re.fullmatch(r"[2-9A-Z]{8}", known["reference"])
    assert (known["status"], known["seller_is_told"]) == ("open", True)
    assert timedelta(0) < moment(known["due_at"]) - trip.clock.now() <= timedelta(days=6)
    assert done(opened.send("GET", "/parcel"))["has_report"] is True
    post.work()
    [text] = [text for text in post.to(BUYER) if "your report" in text]
    assert f"{known['reference'][:4]} {known['reference'][4:]}" in text
    assert "brick" not in text
    assert tasks(support, parcel) == [("open", "wrong_or_empty")]


@pytest.mark.parametrize(
    ("said_on", "read_by"),
    [
        ("2030-03-05T14:20", "2030-03-06T14:20"),
        ("2030-03-08T14:20", "2030-03-11T14:20"),
        ("2030-03-09T10:00", "2030-03-11T23:59"),
        ("2030-12-24T09:00", "2030-12-27T09:00"),
    ],
)
def test_one_working_day_knows_weekends_and_holidays(trip, parcel, buyer, said_on, read_by) -> None:
    trip.clock.advance(datetime.fromisoformat(f"{said_on}+03:00") - trip.clock.now())
    with trip.market.service.kernel.transactions.begin(job_context(trip.clock)) as uow:
        found = AroundCases(uow, lambda: None).read_by(trip.clock.now(), 1)
    assert found.isoformat()[:16] == read_by


def test_reading_it_needs_the_phone_because_the_seller_knows_the_digits_too(
    parcel, buyer, holder
) -> None:
    done(report(buyer(parcel)))
    stranger = buyer(parcel)
    known = done(stranger.send("GET", REPORTS))["report"]
    assert (known["reference"], known["seller_is_told"], known["status"]) == (None, None, "open")
    assert refusal(stranger.send("GET", "/report")) == NEEDS_CHECK
    for path, body in (
        (ADDITIONS, {"words": "All is well"}),
        ("/report/settle", {}),
        ("/report/disagree", {}),
        ("/report/seller-may-see", {"may_see": True}),
    ):
        assert refusal(stranger.send("POST", path, body)) == NEEDS_CHECK
    shown = mine(holder(parcel))
    assert [entry["words"] for entry in shown["entries"]] == [WORDS]
    assert (shown["seller_is_told"], shown["seller_may_see"]) == (True, False)


def test_whoever_has_the_number_now_sees_nothing_of_the_one_before(
    trip, post, buyer, support
) -> None:
    parcel = trip.at_hub(trip.book())
    done(report(buyer(parcel)))
    trip.clock.advance(timedelta(minutes=5))
    post.correct_phone(parcel, "0799 040 111")
    opened = buyer(parcel, "0111")
    assert done(opened.send("GET", REPORTS))["report"] is None
    assert done(opened.send("GET", "/parcel"))["has_report"] is False
    case = case_of(support, parcel)
    assert case["reader_has_changed"] is True
    done(report(opened, kind="not_received", words=""))
    cases = done(support.get(f"/cases?parcel_id={parcel}"))["items"]
    assert [one["status"] for one in cases] == ["closed", "open"]
    assert tasks(support, parcel)[0][0] == "open"


def test_nobody_reaches_the_report_of_another_parcel(trip, post, parcel, buyer, holder) -> None:
    done(report(buyer(parcel)))
    other = holder(trip.book())
    assert refusal(other.send("GET", "/report")) == (404, "no_report")
    assert done(other.send("GET", REPORTS))["report"] is None
    kept = done(photo(buyer(parcel)))["photo_id"]
    assert refusal(report(other, photo_ids=[kept])) == (404, "photo_not_found")
    assert done(other.send("GET", REPORTS))["report"] is None


def test_what_they_write_is_text_and_leaves_no_trace_elsewhere(
    trip, post, parcel, buyer, holder, support, query, caplog
) -> None:
    done(
        report(
            buyer(parcel),
            words=EVIL,
            kind="payment_query",
            trouble="wrong_till",
            mpesa_number="TLT4K7M9QX",
        )
    )
    post.work()
    clean = "<script>alert(1)</script> https://evil.example/pay gnp.exe"
    assert mine(holder(parcel))["entries"][0]["words"] == clean
    case = case_of(support, parcel)
    assert (case["entries"][0]["body"], case["mpesa_number"]) == (clean, "TLT4K7M9QX")
    assert case["proved_by"] == "digits"
    for statement in KEPT_ELSEWHERE:
        for (kept,) in query(statement):
            assert "evil" not in (kept or "")
            assert "TLT4K7M9QX" not in (kept or "")
    assert "evil" not in caplog.text


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"kind": "damaged", "words": "  "}, "words_needed"),
        ({"kind": "damaged", "words": "\u202e\x00"}, "words_needed"),
        ({"kind": "payment_query"}, "trouble_needed"),
        ({"kind": "damaged", "words": "x", "trouble": "wrong_till"}, "trouble_needed"),
        ({"kind": "damaged", "words": "x", "mpesa_number": "TLT4K7M9QX"}, "trouble_needed"),
        ({"kind": "stolen", "words": "x"}, "validation_failed"),
        ({"kind": "other", "words": "x" * 1001}, "validation_failed"),
        (
            {"kind": "other", "words": "x", "photo_ids": [str(uuid4()) for _ in range(4)]},
            "validation_failed",
        ),
    ],
)
def test_what_says_nothing_or_too_much_is_refused(parcel, buyer, body, code) -> None:
    assert refusal(buyer(parcel).send("POST", REPORTS, body)) == (422, code)


def test_not_received_needs_no_words(parcel, buyer) -> None:
    done(report(buyer(parcel), kind="not_received", words=""))


def test_a_report_that_is_sent_twice_is_one(parcel, buyer, query) -> None:
    opened, key = buyer(parcel), uuid4().hex
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda _: report(opened, key=key), range(4)))
    assert [one.status_code for one in answers] == [200] * 4
    assert query('SELECT count(*) FROM "case"') == [(1,)]
    assert query("SELECT count(*) FROM case_entry") == [(1,)]


def test_two_people_at_once_make_one_report(parcel, buyer, query) -> None:
    browsers = [buyer(parcel) for _ in range(4)]
    with ThreadPoolExecutor(4) as pool:
        answers = sorted(one.status_code for one in pool.map(report, browsers))
    assert answers == [200, 409, 409, 409]
    assert query('SELECT count(*) FROM "case"') == [(1,)]
    assert refusal(report(buyer(parcel))) == (409, "report_open")


def became(opened, key):
    return done(opened.send("POST", "/sendings", {"key": key}))["became"]


def test_a_lost_answer_is_done_or_it_never_will_be(parcel, buyer, holder, query) -> None:
    opened, lost, late = buyer(parcel), uuid4().hex, uuid4().hex
    assert became(opened, late) == "never"
    assert not report(opened, key=late).is_success
    assert query('SELECT count(*) FROM "case"') == [(0,)]
    assert became(opened, late) == "never"
    done(report(opened, key=lost))
    assert became(opened, lost) == "done"
    assert became(buyer(parcel), lost) == "done"
    owner, added = holder(parcel), uuid4().hex
    done(owner.send("POST", ADDITIONS, {"words": "And it is wet"}, key=added))
    assert became(owner, added) == "done"


def test_a_sending_that_was_refused_never_happened(parcel, buyer) -> None:
    opened, key = buyer(parcel), uuid4().hex
    done(report(buyer(parcel)))
    assert refusal(report(opened, key=key)) == (409, "report_open")
    assert became(opened, key) == "never"


def test_asking_while_it_is_still_on_its_way_is_never_wrong(parcel, buyer, query) -> None:
    """Whichever comes first, the answer is what happened."""
    opened = buyer(parcel)
    for _ in range(6):
        key = uuid4().hex
        with ThreadPoolExecutor(2) as pool:
            sent = pool.submit(report, opened, key=key)
            asked = pool.submit(became, opened, key)
            assert (asked.result() == "done") is sent.result().is_success
        if sent.result().is_success:
            break


def test_nobody_learns_or_stops_the_sending_of_another_parcel(trip, parcel, buyer) -> None:
    opened, key = buyer(parcel), uuid4().hex
    assert became(buyer(trip.book()), key) == "never"
    done(report(opened, key=key))
    assert became(opened, key) == "done"


def test_a_photo_loses_its_position_and_only_support_sees_it_on_a_recorded_press(
    trip, parcel, buyer, holder, support, query
) -> None:
    opened = buyer(parcel)
    kept = [done(photo(opened))["photo_id"] for _ in range(2)]
    done(report(opened, photo_ids=kept))
    assert mine(holder(parcel))["entries"][0]["photos"] == 2
    case = case_of(support, parcel)
    [first, _] = case["entries"][0]["photos"]
    assert (first["width"], first["height"], first["gone_at"]) == (16, 8, None)
    path = f"/cases/{case['id']}/photos/{first['id']}"
    shown = done(support.get(path))
    content = b64decode(shown["content"])
    assert shown["media_type"] == "image/jpeg"
    assert CAMERA in JPEG
    assert CAMERA not in content
    seen = "SELECT actor_id FROM audit_entry WHERE action = "
    assert len(query(f"{seen}'case.photo_seen'")) == 1
    assert len(query(f"{seen}'case.read'")) == 1
    for somebody in (trip.seller, trip.market.operations):
        assert somebody.get(path).status_code == 403
        assert somebody.get(f"/cases/{case['id']}").status_code == 403
    assert support.get(f"/cases/{uuid4()}/photos/{first['id']}").status_code == 404


@pytest.mark.parametrize(
    ("sent", "code"),
    [(GIF, "photo_kind"), (b"<svg onload=alert(1)>", "photo_kind"), (JPEG[:200], "photo_broken")],
)
def test_what_is_no_photo_is_not_kept(parcel, buyer, query, sent, code) -> None:
    assert refusal(photo(buyer(parcel), sent)) == (422, code)
    assert query("SELECT count(*) FROM case_photo") == [(0,)]


def test_a_photo_that_is_too_large_or_no_base64_is_refused(parcel, buyer) -> None:
    opened = buyer(parcel)
    assert opened.send("POST", "/photos", {"photo": "A" * 4_300_000}).status_code == 413
    assert refusal(opened.send("POST", "/photos", {"photo": "not base64!"})) == (
        422,
        "photo_broken",
    )
    assert refusal(photo(opened, b"\xff\xd8" + bytes(3 * 1024 * 1024)))[0] == 422
    assert report(opened, words="A" * 300_000).status_code == 413


def test_photos_and_reports_have_an_end(parcel, buyer, holder, limits) -> None:
    opened = buyer(parcel)
    answers = [photo(opened).status_code for _ in range(31)]
    assert answers == [200] * 30 + [429]


def test_a_report_holds_twelve_photos(parcel, holder, query) -> None:
    owner = holder(parcel)
    done(report(owner))
    for _ in range(4):
        three = [done(photo(owner))["photo_id"] for _ in range(3)]
        done(owner.send("POST", ADDITIONS, {"photo_ids": three}))
    one = done(photo(owner))["photo_id"]
    more = owner.send("POST", ADDITIONS, {"photo_ids": [one]})
    assert refusal(more) == (409, "report_full")


def test_the_seller_hears_that_there_is_a_report_and_the_rest_only_with_a_yes(
    trip, post, parcel, holder, support
) -> None:
    owner = holder(parcel)
    kept = done(photo(owner))["photo_id"]
    done(report(owner, photo_ids=[kept]))
    post.work()
    [text] = [one.text for one in post.taken if "tells us" in one.text]
    assert "wrong or empty" in text
    path = f"/parcels/{parcel}/case"
    seen = trip.seller.get(path)
    shown = done(seen)["case"]
    assert (shown["kind"], shown["seller_may_see"], shown["entries"]) == (
        "wrong_or_empty",
        False,
        [],
    )
    assert "brick" not in seen.text
    [found] = case_of(support, parcel)["entries"][0]["photos"]
    assert trip.seller.get(f"{path}/photos/{found['id']}").status_code == 404
    done(owner.send("POST", "/report/seller-may-see", {"may_see": True}))
    done(say(support, case_of(support, parcel), "question", "Was the seal broken?"))
    assert [entry["body"] for entry in done(trip.seller.get(path))["case"]["entries"]] == [WORDS]
    assert done(trip.seller.get(f"{path}/photos/{found['id']}"))["media_type"] == "image/jpeg"
    done(owner.send("POST", "/report/seller-may-see", {"may_see": False}))
    assert done(trip.seller.get(path))["case"]["entries"] == []
    assert trip.seller.get(f"{path}/photos/{found['id']}").status_code == 404


def test_a_seller_who_may_be_the_one_who_asked_for_more_hears_nothing(
    trip, post, parcel, buyer
) -> None:
    done(report(buyer(parcel), kind="payment_query", trouble="asked_for_more", words=""))
    post.work()
    assert not [one for one in post.taken if "tells us" in one.text]
    assert done(trip.seller.get(f"/parcels/{parcel}/case"))["case"] is None


def test_another_seller_learns_nothing(trip, parcel, buyer) -> None:
    done(report(buyer(parcel), seller_may_see=True))
    other = trip.market.seller("Wanja Shoes")
    assert refusal(other.get(f"/parcels/{parcel}/case")) == (404, "not_found")


def test_a_question_an_answer_and_a_yes(trip, post, parcel, holder, support) -> None:
    owner = holder(parcel)
    done(report(owner))
    case = case_of(support, parcel)
    assert mine(owner)["status"] == "in_progress"
    done(say(support, case, "question"))
    assert tasks(support, parcel) == [("resolved", "wrong_or_empty")]
    shown = mine(owner)
    assert (shown["status"], shown["due_at"]) == ("waiting_on_customer", None)
    assert moment(shown["waits_until"]) == trip.clock.now() + timedelta(days=7)
    assert shown["entries"][-1] == {
        "kind": "question",
        "is_ours": True,
        "words": "Which colour did you order?",
        "at": shown["entries"][-1]["at"],
        "photos": 0,
    }
    post.work()
    assert "question about your report" in post.to(BUYER)[-1]
    done(owner.send("POST", ADDITIONS, {"words": "Blue"}))
    assert mine(owner)["status"] == "open"
    assert sorted(tasks(support, parcel))[0] == ("open", "wrong_or_empty")
    done(say(support, case_of(support, parcel), "answer", "The seller sends the blue one."))
    post.work()
    assert "answered your report" in post.to(BUYER)[-1]
    assert "blue one" not in post.to(BUYER)[-1]
    done(owner.send("POST", "/report/settle", {}))
    done(owner.send("POST", "/report/settle", {}))
    shown = mine(owner)
    assert (shown["status"], shown["closed_because"]) == ("closed", "settled")
    assert done(owner.send("GET", REPORTS))["report"] is None
    assert refusal(owner.send("POST", ADDITIONS, {"words": "x"})) == (409, "report_closed")
    done(report(owner, words="Now it is torn"))
    assert mine(owner)["entries"][0]["words"] == "Now it is torn"


def test_after_a_no_a_colleague_answers(trip, parcel, holder, support) -> None:
    owner = holder(parcel)
    done(report(owner))
    assert refusal(owner.send("POST", "/report/disagree", {})) == (409, "nothing_answered")
    done(say(support, case_of(support, parcel), "answer", "We found nothing wrong."))
    for _ in range(2):
        done(owner.send("POST", "/report/disagree", {}))
    shown = mine(owner)
    assert (shown["status"], shown["has_objected"]) == ("open", True)
    assert [entry["kind"] for entry in shown["entries"]] == ["opened", "answer", "objected"]
    assert ("open", "wrong_or_empty") in tasks(support, parcel)
    again = say(support, case_of(support, parcel), "answer", "Still nothing.")
    assert refusal(again) == (403, "second_person_needed")
    colleague = trip.support()
    done(say(colleague, case_of(colleague, parcel), "answer", "You are right."))
    assert mine(owner)["status"] == "resolved"


def test_nobody_answers_what_they_have_not_read(parcel, holder, support) -> None:
    owner = holder(parcel)
    done(report(owner))
    case = case_of(support, parcel)
    done(owner.send("POST", ADDITIONS, {"words": "I found it at my neighbour's"}))
    assert refusal(say(support, case, "answer", "We look for it.")) == (409, "stale_version")


@pytest.mark.parametrize("text", ["Pay at https://x.co", "see www.x.y", "go to easylocker.co.ke"])
def test_our_answers_hold_no_link(parcel, buyer, support, text) -> None:
    done(report(buyer(parcel)))
    assert refusal(say(support, case_of(support, parcel), "answer", text)) == (422, "link_in_text")


def test_the_task_ends_with_an_answer_and_not_by_hand(parcel, buyer, support) -> None:
    done(report(buyer(parcel)))
    [task] = done(support.get(f"/custody-exceptions?parcel_id={parcel}&kind=buyer_report"))["items"]
    body = {"version": task["version"], "ruling": "noted", "resolution": "Seen"}
    answer = support.send("POST", f"/custody-exceptions/{task['id']}/resolve", body)
    assert refusal(answer) == (409, "answer_the_report")


def test_silence_moves_it_on(trip, parcel, holder, support, run_jobs) -> None:
    owner = holder(parcel)
    done(report(owner))
    done(say(support, case_of(support, parcel), "question"))
    trip.clock.advance(timedelta(days=6))
    run_jobs()
    assert mine(owner)["status"] == "waiting_on_customer"
    trip.clock.advance(timedelta(days=1))
    run_jobs()
    shown = mine(owner)
    assert (shown["status"], shown["waits_until"]) == ("open", None)
    support = trip.market.service.sign_in_again(support)
    assert ("open", "wrong_or_empty") in tasks(support, parcel)
    done(say(support, case_of(support, parcel), "answer", "The seller pays."))
    trip.clock.advance(timedelta(days=7))
    run_jobs()
    shown = mine(holder(parcel))
    assert (shown["status"], shown["closed_because"]) == ("closed", "silent")


def test_photos_are_deleted_after_their_time_and_unused_ones_after_an_hour(
    trip, parcel, holder, support, run_jobs, query
) -> None:
    owner = holder(parcel)
    kept, unused = (done(photo(owner))["photo_id"] for _ in range(2))
    done(report(owner, photo_ids=[kept]))
    trip.clock.advance(timedelta(hours=1))
    run_jobs()
    assert query("SELECT id::text FROM case_photo") == [(kept,)]
    late = owner.send("POST", ADDITIONS, {"photo_ids": [unused]})
    assert refusal(late) == (404, "photo_not_found")
    done(owner.send("POST", "/report/settle", {}))
    trip.clock.advance(timedelta(days=89))
    run_jobs()
    assert query("SELECT gone_at IS NULL FROM case_photo") == [(True,)]
    trip.clock.advance(timedelta(days=1))
    run_jobs()
    assert query("SELECT content IS NULL, gone_at IS NOT NULL FROM case_photo") == [(True, True)]
    support = trip.market.service.sign_in_again(support)
    case = case_of(support, parcel)
    [gone] = case["entries"][0]["photos"]
    assert gone["gone_at"]
    answer = support.get(f"/cases/{case['id']}/photos/{gone['id']}")
    assert refusal(answer) == (404, "photo_gone")
