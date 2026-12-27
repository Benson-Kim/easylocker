"""A buyer at the counter says "I have paid": what a device may report, and what happens until the
seller answers. Never does the parcel go on the buyer's word."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from devdb.identity import done, moment, refusal
from devdb.written import without_random

from app.features.pay_on_delivery.adapters import LoggedPaymentNotices
from app.features.pay_on_delivery.consumers import NoPaymentNotices, notices_from_settings
from app.features.pay_on_delivery.ports import RecipientUpdate, SellerReminder

REFUSED = ("CONFLICT", "WRONG_STATE")
APPLIED = ("APPLIED", None)


def claimed(counter) -> str:
    parcel = counter.waiting()
    assert counter.send(counter.claiming(parcel)) == [APPLIED]
    return parcel


def status_of(counter, parcel) -> str:
    return counter.crew.world.holder_of(parcel)[0]


def deadline(counter, parcel) -> tuple[datetime, str | None]:
    found = done(counter.seller.get(f"/parcels/{parcel}"))
    return moment(found["pickup_deadline"]), found["deadline_paused_since"]


def test_from_the_booking_to_the_delivery_with_the_sellers_confirmation(counter) -> None:
    seller, parcel = counter.seller, counter.waiting()
    assert status_of(counter, parcel) == "AT_POINT"

    said = counter.send(counter.claiming(parcel), counter.releasing(parcel))

    assert said == [APPLIED, REFUSED]
    assert counter.crew.exceptions()[0]["detail"] == "PaymentOutstanding"
    assert status_of(counter, parcel) == "AT_POINT"
    [waits] = done(seller.get("/pay-on-delivery?status=CLAIMED_PAID"))["items"]
    assert (waits["parcel_id"], waits["recipient_name"]) == (parcel, "Achieng Otieno")
    done(counter.answer(parcel, "confirm"))
    assert counter.send(counter.releasing(parcel)) == [APPLIED]

    shown = done(seller.get(f"/parcels/{parcel}"))
    assert (shown["status"], shown["pay_on_delivery_status"]) == ("DELIVERED", "CONFIRMED")
    for step in ("dispute", "confirm"):
        refused = counter.answer(parcel, step)
        assert refusal(refused) == (409, "not_possible_in_this_state")
    assert counter.payment(parcel)["confirmed_by"] == seller.session()["person"]["id"]


@pytest.mark.parametrize(
    ("answers", "released"),
    [
        ([], False),
        (["claim"], False),
        (["claim", "dispute"], False),
        (["confirm"], True),
        (["claim", "confirm"], True),
        (["waive"], True),
        (["claim", "dispute", "waive"], True),
    ],
)
def test_every_release_path_checks_payment(counter, answers, released) -> None:
    """A device's hand-over, and support that accepts a refused one with a reason."""
    parcel = counter.waiting()
    for answer in answers:
        if answer == "claim":
            assert counter.send(counter.claiming(parcel)) == [APPLIED]
        else:
            body = {"reason": "AGREED_WITH_RECIPIENT"} if answer == "waive" else {}
            done(counter.answer(parcel, answer, **body))

    assert counter.send(counter.releasing(parcel)) == [APPLIED if released else REFUSED]

    assert (status_of(counter, parcel) == "DELIVERED") is released
    if not released:
        assert not accepted_by_support(counter).is_success
        assert status_of(counter, parcel) == "AT_POINT"


def accepted_by_support(counter):
    market = counter.market
    support = market.service.join(market.admin, "support")
    [item] = done(support.get("/custody-exceptions?status=open"))["items"]
    path = f"/custody-exceptions/{item['id']}"
    version = done(support.send("POST", f"{path}/review", {"version": item["version"]}))["version"]
    ruling = {"version": version, "ruling": "accepted", "resolution": "The seller was paid"}
    return support.send("POST", f"{path}/resolve", ruling)


def test_a_parcel_that_left_too_early_is_put_right_once_the_seller_confirms(counter) -> None:
    """The shop was offline and gave it away. Its event comes before the seller's answer."""
    parcel = claimed(counter)
    assert counter.send(counter.releasing(parcel)) == [REFUSED]
    done(counter.answer(parcel, "confirm"))

    assert accepted_by_support(counter).is_success
    assert status_of(counter, parcel) == "DELIVERED"


def test_one_of_two_people_who_answer_at_once_is_heard(counter, query) -> None:
    clerk = counter.market.service.join(counter.seller, "seller_staff")
    for _ in range(3):
        parcel = counter.waiting()
        assert counter.send(counter.claiming(parcel)) == [("APPLIED", None)]
        together = Barrier(2)

        def send(sent, parcel=parcel, together=together):
            person, step = sent
            together.wait()
            answer = counter.answer(parcel, step, person, version=2)
            return step, answer.status_code, answer.json()

        with ThreadPoolExecutor(2) as pool:
            answers = list(pool.map(send, [(counter.seller, "confirm"), (clerk, "dispute")]))

        assert sorted(code for _, code, _ in answers) == [200, 409]
        [won] = [step for step, code, _ in answers if code == 200]
        [lost] = [body for _, code, body in answers if code == 409]
        said = {"confirm": "CONFIRMED", "dispute": "DISPUTED"}[won]
        payment = counter.payment(parcel)
        assert (payment["status"], payment["version"]) == (said, 3)
        assert lost["error"]["code"] == "stale_version"
        assert (payment["confirmed_at"] is None) is (won == "dispute")
        assert (payment["disputed_at"] is None) is (won == "confirm")


def test_the_first_claim_counts_and_the_time_is_the_servers(counter) -> None:
    parcel = counter.waiting()
    first = counter.claiming(parcel)
    counter.clock.advance(timedelta(hours=6))
    assert counter.send(first) == [APPLIED]
    heard = counter.payment(parcel)
    assert moment(heard["claimed_at"]) == counter.clock.now()
    counter.clock.advance(timedelta(minutes=1))

    assert counter.send(first, counter.claiming(parcel)) == [("DUPLICATE", None), APPLIED]

    assert counter.payment(parcel) == {**heard, "as_of": counter.payment(parcel)["as_of"]}


def test_only_the_holder_can_pass_a_claim_on(counter, query) -> None:
    parcel, stranger = counter.waiting(), counter.crew.phone()

    assert counter.send(counter.claiming(parcel, stranger), unit=stranger) == [
        ("PENDING", "WAITING_FOR_HOLDER")
    ]

    assert counter.payment(parcel)["status"] == "EXPECTED"
    counter.clock.advance(timedelta(hours=48))
    counter.crew.world.run_job("recheck_pending")
    assert counter.payment(parcel)["status"] == "EXPECTED"
    [(state, flags)] = query(
        "SELECT applied_state, flags FROM device_event_outcome"
        " WHERE 'CLAIM_NOT_COUNTED' = ANY (flags)"
    )
    assert (state, flags) == ("applied", ["CLAIM_NOT_COUNTED"])
    assert counter.crew.exceptions() == []


def test_a_claim_that_comes_before_the_hand_off_waits_for_it(counter) -> None:
    """The rider who brought the parcel is offline longer than the shop."""
    parcel, rider = counter.book(), counter.crew.phone()
    seller = counter.dropping_off(parcel).payload["from_holder"]
    counter.crew.world.partners.grants.known.clear()
    fetched = counter.crew.move(
        rider,
        parcel,
        type(rider.holder)(**seller),
        rider,
        kind="COLLECT",
        grant_id=counter.code(parcel, "COLLECT"),
    )
    shop = counter.crew.desk(counter.shop.holder)
    brought = counter.crew.move(shop, parcel, rider, shop)
    assert counter.send(brought, counter.claiming(parcel, shop), unit=shop) == [
        ("PENDING", "WAITING_FOR_HOLDER"),
        ("PENDING", "WAITING_FOR_HOLDER"),
    ]

    assert counter.send(fetched, unit=rider) == [APPLIED]

    assert status_of(counter, parcel) == "AT_POINT"
    assert counter.payment(parcel)["status"] == "CLAIMED_PAID"


def test_a_claim_about_an_unknown_a_prepaid_or_a_delivered_parcel_does_nothing(
    counter, rows
) -> None:
    prepaid = counter.waiting("0")
    assert counter.send(counter.claiming(prepaid)) == [APPLIED]
    assert counter.send(counter.releasing(prepaid)) == [APPLIED]
    paid = claimed(counter)
    done(counter.answer(paid, "confirm"))
    assert counter.send(counter.releasing(paid), counter.claiming(paid)) == [APPLIED, APPLIED]
    unknown = counter.send(counter.claiming(str(uuid4())), counter.crew.beat(counter.shop))
    assert unknown == [("PENDING", "UNKNOWN_PARCEL"), APPLIED]

    assert counter.payment(paid)["status"] == "CONFIRMED"
    assert rows("cod_record") == 1


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"parcel_id": "yes"},
        {"parcel_id": str(uuid4()), "status": "CONFIRMED"},
        {"parcel_id": str(uuid4()), "amount": 500},
    ],
)
def test_a_device_cannot_say_more_than_that_it_was_told(counter, fields) -> None:
    event = counter.shop.device.record_unchecked("PAYMENT_CLAIMED", fields)
    assert counter.send(event) == [("QUARANTINED", "MALFORMED")]


@pytest.mark.parametrize("kind", ["PAYMENT_CONFIRMED", "PAYMENT_WAIVED", "COD_CONFIRMED"])
def test_no_manual_mark_paid(counter, kind) -> None:
    parcel = claimed(counter)
    event = counter.shop.device.record_unchecked(kind, {"parcel_id": parcel})
    assert counter.send(event) == [("QUARANTINED", "MALFORMED")]
    assert counter.payment(parcel)["status"] == "CLAIMED_PAID"


def test_the_seller_is_reminded_and_then_the_buyer_may_leave_without_losing_time(counter) -> None:
    parcel = claimed(counter)
    ends, paused_since = deadline(counter, parcel)
    assert paused_since is None
    assert counter.after(minutes=4) == 0
    assert counter.messages() == []

    assert counter.after(minutes=1) == 1
    [reminder] = counter.messages()
    assert isinstance(reminder, SellerReminder)
    assert (str(reminder.seller_id), str(reminder.parcel_id)) == (
        counter.seller.organisation_id,
        parcel,
    )
    assert counter.after(minutes=9) == 0

    assert counter.after(minutes=1) == 1
    [update] = counter.messages()
    assert isinstance(update, RecipientUpdate)
    assert (str(update.parcel_id), update.status.value) == (parcel, "CLAIMED_PAID")
    assert update.recipient_phone.reveal() == "+254712345678"
    told_at = counter.clock.now()
    assert deadline(counter, parcel) == (ends, told_at.isoformat().replace("+00:00", "Z"))
    assert counter.send(counter.releasing(parcel)) == [REFUSED]

    assert counter.after(hours=5) == 0
    done(counter.answer(parcel, "confirm"))

    assert deadline(counter, parcel) == (ends + timedelta(hours=5), None)
    [answer] = counter.messages()
    assert (answer.status.value, counter.messages()) == ("CONFIRMED", [])


def test_after_a_day_it_is_work_for_support_until_the_seller_answers(counter) -> None:
    market = counter.market
    parcel, quick = claimed(counter), claimed(counter)
    done(counter.answer(quick, "confirm"))
    support = market.service.join(market.admin, "support")
    counter.after(hours=23)
    support = market.service.sign_in_again(support)
    queue = "/pay-on-delivery?with_support=true"
    assert done(support.get(queue))["items"] == []

    assert counter.after(hours=1) == 1

    support = market.service.sign_in_again(support)
    [work] = done(support.get(queue))["items"]
    assert (work["parcel_id"], work["seller_id"]) == (parcel, counter.seller.organisation_id)
    assert work["with_support_since"] is not None
    assert status_of(counter, parcel) == "AT_POINT"
    done(counter.answer(parcel, "confirm"))
    assert done(support.get(queue))["items"] == []


def test_a_disputed_payment_starts_the_clock_and_tells_the_buyer(counter) -> None:
    parcel = claimed(counter)
    ends, _ = deadline(counter, parcel)
    assert counter.after(minutes=15) == 2
    assert len(counter.messages()) == 2
    counter.clock.advance(timedelta(hours=1))

    done(counter.answer(parcel, "dispute"))

    assert deadline(counter, parcel) == (ends + timedelta(hours=1), None)
    assert [notice.status.value for notice in counter.messages()] == ["DISPUTED"]
    assert counter.after(hours=48) == 0


def test_nobody_hears_what_is_no_longer_true(counter) -> None:
    parcel = claimed(counter)
    assert counter.after(minutes=15) == 2
    done(counter.answer(parcel, "confirm"))

    assert [notice.status.value for notice in counter.messages()] == ["CONFIRMED"]
    answered_at_once = claimed(counter)
    done(counter.answer(answered_at_once, "confirm"))
    assert counter.messages() == []


def test_the_times_are_settings(counter) -> None:
    for name, value in (
        ("remind_seller_minutes", 1),
        ("wait_or_leave_minutes", 2),
        ("support_after_hours", 1),
    ):
        staff = counter.market.service.sign_in_again(counter.market.operations)
        body = {"version": 0, "value": value}
        done(staff.send("PUT", f"/settings/pay_on_delivery.{name}", body))
    claimed(counter)

    assert [counter.after(minutes=wait) for wait in (1, 1, 57, 1)] == [1, 1, 0, 1]


def test_a_parcel_that_comes_back_while_the_answer_is_overdue_loses_no_time(counter) -> None:
    parcel, rider = claimed(counter), counter.crew.phone()
    counter.after(minutes=15)
    out = counter.crew.move(counter.shop, parcel, counter.shop, rider)
    assert counter.send(out) == [APPLIED]
    assert done(counter.seller.get(f"/parcels/{parcel}"))["deadline_paused_since"] is None
    back = counter.crew.move(rider, parcel, rider, counter.shop)

    assert counter.send(back, unit=rider) == [APPLIED]

    ends, paused_since = deadline(counter, parcel)
    assert paused_since is not None
    counter.clock.advance(timedelta(hours=2))
    done(counter.answer(parcel, "confirm"))
    assert deadline(counter, parcel) == (ends + timedelta(hours=2), None)


def test_a_claim_outlives_its_parcel_until_support_settles_it(counter, query) -> None:
    """Silence must not pay. Nobody is told to wait any more, and the matter stays open."""
    parcel = claimed(counter)
    query(
        "UPDATE parcel SET status = 'RETURNED', holder_kind = 'SELLER',"
        " holder_id = seller_organisation_id RETURNING 1"
    )

    assert counter.after(minutes=25) == 1

    sent = counter.messages()
    assert [side for side, _ in sent] == ["seller", "recipient"]
    assert {notice.status.value for _, notice in sent} == {"CLAIMED_PAID"}
    [open_matter] = done(counter.seller.get("/pay-on-delivery"))["items"]
    assert open_matter["parcel_id"] == parcel
    assert counter.after(hours=24) == 1
    queue = done(counter.staff("support").get("/pay-on-delivery?with_support=true"))["items"]
    assert [item["parcel_id"] for item in queue] == [parcel]


def test_money_that_comes_after_a_no_can_still_be_confirmed(counter) -> None:
    parcel = claimed(counter)
    done(counter.answer(parcel, "dispute"))

    done(counter.answer(parcel, "confirm"))

    assert counter.send(counter.releasing(parcel)) == [APPLIED]
    shown = counter.payment(parcel)
    assert shown["status"] == "CONFIRMED"
    assert shown["disputed_at"] is not None


def test_a_buyer_who_paid_again_is_heard_again_and_the_seller_is_asked_again(counter) -> None:
    parcel = claimed(counter)
    counter.after(minutes=15)
    done(counter.answer(parcel, "dispute"))
    counter.messages()

    assert counter.send(counter.claiming(parcel)) == [APPLIED]

    again = counter.payment(parcel)
    assert (again["status"], again["claims"]) == ("CLAIMED_PAID", 2)
    assert (counter.after(minutes=5), counter.after(minutes=10)) == (1, 1)
    assert len(counter.messages()) == 2
    assert deadline(counter, parcel)[1] is not None


def test_saying_it_over_and_over_does_not_hold_the_shelf(counter) -> None:
    parcel = claimed(counter)
    for _ in range(2):
        done(counter.answer(parcel, "dispute"))
        assert counter.send(counter.claiming(parcel)) == [APPLIED]
    done(counter.answer(parcel, "dispute"))

    assert counter.send(counter.claiming(parcel)) == [APPLIED]

    assert counter.payment(parcel)["status"] == "DISPUTED"
    assert counter.after(days=4) == 0
    assert counter.expire() == 1
    done(counter.answer(parcel, "confirm"))


def test_a_seller_who_is_never_reached_does_not_hold_the_parcel_for_ever(counter) -> None:
    parcel = claimed(counter)
    ends, _ = deadline(counter, parcel)
    counter.after(hours=24)
    counter.after(days=6, hours=23)
    counter.seller = counter.market.service.sign_in_again(counter.seller)
    assert counter.expire() == 0
    assert deadline(counter, parcel)[1] is not None
    counter.messages()

    assert counter.after(hours=1) == 1

    [notice] = counter.messages()
    assert (notice.wait_is_over, notice.status.value) == (True, "CLAIMED_PAID")
    goes_on_until, paused_since = deadline(counter, parcel)
    assert paused_since is None
    assert goes_on_until == ends + timedelta(days=7)
    assert counter.send(counter.releasing(parcel)) == [REFUSED]
    counter.clock.advance(goes_on_until - counter.clock.now())
    assert counter.expire() == 1
    assert status_of(counter, parcel) == "EXPIRED"
    support = counter.staff("support")
    queue = done(support.get("/pay-on-delivery?with_support=true"))["items"]
    assert [item["parcel_id"] for item in queue] == [parcel]


def test_time_does_not_run_out_between_the_claim_and_the_answer(counter) -> None:
    parcel = counter.waiting()
    ends, _ = deadline(counter, parcel)
    counter.clock.advance(ends - counter.clock.now() - timedelta(minutes=5))
    assert counter.send(counter.claiming(parcel)) == [APPLIED]
    counter.after(minutes=6)

    assert counter.expire() == 0

    done(counter.answer(parcel, "confirm"))
    assert counter.expire() == 0
    left = deadline(counter, parcel)[0] - counter.clock.now()
    assert left == timedelta(hours=24)


def test_a_no_leaves_the_last_day_where_it_was(counter) -> None:
    parcel = counter.waiting()
    ends, _ = deadline(counter, parcel)
    counter.clock.advance(ends - counter.clock.now() - timedelta(minutes=5))
    counter.send(counter.claiming(parcel))
    counter.after(minutes=6)
    done(counter.answer(parcel, "dispute"))

    assert deadline(counter, parcel) == (ends, None)
    assert counter.expire() == 1


def test_a_parcel_nobody_fetched_expires_and_can_still_be_handed_over(counter) -> None:
    parcel = counter.waiting("0")
    ends, _ = deadline(counter, parcel)
    counter.clock.advance(ends - counter.clock.now() - timedelta(minutes=1))
    assert counter.expire() == 0
    counter.clock.advance(timedelta(minutes=1))

    assert (counter.expire(), counter.expire()) == (1, 0)

    assert status_of(counter, parcel) == "EXPIRED"
    assert counter.send(counter.releasing(parcel)) == [APPLIED]


def test_two_workers_and_the_seller_at_once_do_each_step_once(counter, query) -> None:
    for _ in range(3):
        parcel = claimed(counter)
        ends, _ = deadline(counter, parcel)
        counter.clock.advance(timedelta(minutes=15))
        together = Barrier(3)

        def run(work, together=together):
            together.wait()
            return work()

        def confirm(parcel=parcel):
            return counter.answer(parcel, "confirm", version=2).status_code

        with ThreadPoolExecutor(3) as pool:
            taken, again, answer = pool.map(run, [counter.chase, counter.chase, confirm])

        assert answer == 200
        assert taken + again in (0, 2)
        assert deadline(counter, parcel) == (ends, None)
    steps = query(
        "SELECT subject_id, count(*) FROM audit_entry"
        " WHERE action = 'pay_on_delivery.chased' GROUP BY subject_id"
    )
    assert all(count == 1 for _, count in steps)


def test_a_confirmation_and_a_hand_over_at_once_never_release_unpaid(counter) -> None:
    for _ in range(3):
        parcel, together = claimed(counter), Barrier(2)
        handed = counter.releasing(parcel)

        def confirm(parcel=parcel, together=together):
            together.wait()
            return counter.answer(parcel, "confirm", version=2).status_code

        def release(handed=handed, together=together):
            together.wait()
            return counter.send(handed)

        with ThreadPoolExecutor(2) as pool:
            confirmed, released = pool.submit(confirm), pool.submit(release)
            assert confirmed.result() == 200
            [outcome] = released.result()

        assert outcome in (APPLIED, REFUSED)
        assert (status_of(counter, parcel) == "DELIVERED") is (outcome == APPLIED)


def test_no_phone_till_or_amount_reaches_the_log_or_the_outbox(counter, query, caplog) -> None:
    parcel = claimed(counter)
    counter.after(minutes=15)
    notices = counter.messages()
    caplog.set_level("INFO")
    for notice in notices:
        send = (
            LoggedPaymentNotices().remind_seller
            if isinstance(notice, SellerReminder)
            else LoggedPaymentNotices().update_recipient
        )
        send(notice, message_id=uuid4(), timeout=timedelta(seconds=1))
    written = str([vars(record) for record in caplog.records])
    kept = str(query("SELECT payload FROM outbox")) + str(query("SELECT snapshot FROM audit_entry"))

    assert len(notices) == 2
    assert parcel in written
    for text in (written, kept, repr(notices)):
        assert "55501" not in without_random(text)
        assert "712345678" not in text


def test_a_deployment_without_a_message_provider_does_not_start(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://app:x@localhost/x")
    monkeypatch.setenv("ENVIRONMENT", "production")
    notices_from_settings.cache_clear()
    with pytest.raises(NoPaymentNotices):
        notices_from_settings()
    notices_from_settings.cache_clear()
