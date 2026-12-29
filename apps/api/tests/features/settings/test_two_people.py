"""The settings that say when a second person is needed are changed by two people."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from devdb.places import Places

from app.features.settings.domain.registry import REGISTRY
from app.shared.access import Permission

VALUE = "grants.second_person_above_value"
NEW = {
    "approvals.valid_hours": 24,
    "grants.max_tries": 4,
    VALUE: "9000.00",
    "locations.interim_activation": False,
    "staff.fresh_minutes": 5,
    "liability.cap_amount": "9000.00",
    "sellers.max_declared_value": "20000.00",
    "watch.late_hours": 700,
    "custody.unconfirmed_alert_hours": 300,
    "riders.emergency_number": 112,
    "invitations.valid_days": 30,
    "messages.support_phone": "0712 000 999",
    "messages.alarm_after_minutes": 120,
    "messages.take_over_minutes": 1440,
    "messages.expected_after_days": 14,
    "messages.closed_days": "12-25 12-26 12-27",
    "phone_menu.takes_refusals": True,
    "phone_menu.takes_payment_answers": True,
    "pickup.more_time_times": 3,
    "pickup.more_time_hours": 48,
}


def ask(person, name=VALUE, value="9000.00", version=0, **more):
    body = {"name": name, "value": value, "version": version, "reason": "Fewer calls", **more}
    return person.send("POST", "/setting-requests", body)


def decide(person, request, step="approve", version=1):
    path = f"/setting-requests/{request['id']}/{step}"
    return person.send("POST", path, {"version": version})


def refusal(answer):
    return answer.status_code, answer.json()["error"]["code"]


def ok(answer):
    assert answer.is_success, answer.text
    return answer.json()


@pytest.fixture
def two(places: Places):
    return places.operations(), places.operations()


def test_these_and_only_these_take_two() -> None:
    guarded = {name for name, key in REGISTRY.items() if key.needs_two}
    alone = {name for name in REGISTRY if name not in guarded}
    assert alone == {
        "bookings.per_person_per_minute",
        "bookings.per_seller_per_minute",
        "bookings.prepay_refusals_per_day",
        "capacity.reservation_hours",
        "delivery.attempt_limit",
        "delivery.hours_between_attempts",
        "delivery.left_early_counts",
        "delivery.refused_goes_back_minutes",
        "devices.hear_within_hours",
        "locations.offline_after_minutes",
        "messages.code_report_seconds",
        "messages.cut_off_hour",
        "messages.last_hour",
        "messages.late_from_hour",
        "messages.most_late_notices",
        "messages.most_sends",
        "messages.provider_timeout_seconds",
        "messages.quiet_from_hour",
        "messages.quiet_until_hour",
        "messages.report_minutes",
        "messages.support_closes_hour",
        "messages.support_opens_hour",
        "messages.swahili_first",
        "pickup.expiry_grace_minutes",
        "pickup.locker_window_hours",
        "pickup.minimum_notice_hours",
        "pickup.staffed_window_hours",
        "pricing.quote_valid_minutes",
        "sellers.parcels_per_day",
    }
    assert set(NEW) <= guarded


@pytest.mark.parametrize("name", list(NEW))
def test_nobody_changes_one_alone_and_two_do(two, name) -> None:
    first, second = two
    before = ok(first.get(f"/settings/{name}"))
    assert before["needs_two_people"] is True
    for more in ({}, {"effective_from": "2040-01-01T00:00:00Z"}):
        body = {"version": 0, "value": NEW[name], **more}
        alone = first.send("PUT", f"/settings/{name}", body)
        assert refusal(alone) == (409, "second_person_needed")

    asked = ok(ask(first, name, NEW[name]))
    assert refusal(decide(first, asked)) == (403, "second_person_needed")
    assert ok(first.get(f"/settings/{name}"))["value"] == before["value"]

    agreed = ok(decide(second, asked))
    assert (agreed["status"], agreed["requested_by"], agreed["decided_by"]) == (
        "approved",
        first.user_id,
        second.user_id,
    )
    assert (asked["requested_by_name"], asked["decided_by_name"]) == ("Test Person", None)
    listed = ok(second.get("/setting-requests"))["items"]
    assert [one["decided_by_name"] for one in listed] == ["Test Person"]
    assert ok(first.get(f"/settings/{name}"))["value"] == NEW[name]
    [kept] = ok(first.get(f"/settings/{name}/history"))["items"]
    assert (kept["changed_by"], kept["approved_by"]) == (first.user_id, second.user_id)
    assert kept["reason"] == "Fewer calls"


@pytest.mark.parametrize("value", ["1.00", "9000.00"])
def test_lower_takes_two_as_well(two, value) -> None:
    body = {"version": 0, "value": value}
    alone = two[0].send("PUT", f"/settings/{VALUE}", body)
    assert refusal(alone) == (409, "second_person_needed")


def test_a_planned_change_is_agreed_to_with_its_day(two, places: Places) -> None:
    tomorrow = places.clock.now() + timedelta(days=1)
    asked = ok(ask(two[0], effective_from=tomorrow.isoformat()))
    ok(decide(two[1], asked))
    assert ok(two[0].get(f"/settings/{VALUE}"))["value"] == "5000.00"
    places.clock.advance(timedelta(days=1))
    assert ok(two[0].get(f"/settings/{VALUE}"))["value"] == "9000.00"


def test_a_day_that_passed_while_it_waited_becomes_now(two, places: Places) -> None:
    soon = places.clock.now() + timedelta(hours=1)
    asked = ok(ask(two[0], effective_from=soon.isoformat()))
    places.clock.advance(timedelta(hours=2))
    ok(decide(two[1], asked))
    [kept] = ok(two[0].get(f"/settings/{VALUE}/history"))["items"]
    starts = datetime.fromisoformat(kept["effective_from"].replace("Z", "+00:00"))
    assert starts == places.clock.now()


def test_only_what_was_asked_is_agreed_to(two) -> None:
    first, second = two
    asked = ok(ask(first))
    assert refusal(ask(second, value="99.00")) == (409, "setting_already_requested")
    ok(decide(second, asked, "decline"))
    assert refusal(decide(second, asked, version=2)) == (409, "request_closed")
    assert ok(first.get(f"/settings/{VALUE}"))["version"] == 0

    other = ok(ask(second, value="99.00"))
    ok(decide(first, other))
    assert refusal(ask(first, version=0)) == (409, "stale_version")


def test_a_request_lasts_as_long_as_an_approval(two, places: Places) -> None:
    asked = ok(ask(two[0]))
    places.clock.advance(timedelta(hours=72))
    assert refusal(decide(two[1], asked)) == (409, "approval_expired")
    assert ok(two[0].get(f"/setting-requests/{asked['id']}"))["status"] == "lapsed"
    ok(decide(two[1], ok(ask(two[0]))))


def test_two_answers_at_once_make_one_change(two, places: Places) -> None:
    asked, others = ok(ask(two[0])), [places.operations() for _ in range(4)]
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda person: decide(person, asked).status_code, others))
    assert sorted(answers) == [200, 409, 409, 409]
    assert ok(two[0].get(f"/settings/{VALUE}"))["version"] == 1


def test_what_is_refused(two, places: Places) -> None:
    first = two[0]
    assert refusal(ask(first, "pricing.quote_valid_minutes", 10)) == (409, "one_is_enough")
    assert refusal(ask(first, "grants.nothing", 10)) == (404, "unknown_setting")
    assert ask(first, value="-1").status_code == 422
    assert ask(first, reason=" ").status_code == 422
    assert refusal(ask(first, location_id=str(first.user_id))) == (422, "scope_not_allowed")
    reader = places.person(everywhere={Permission.SETTINGS_READ})
    asked = ok(ask(first))
    assert ask(reader).status_code == decide(reader, asked).status_code == 403
    [seen] = ok(reader.get("/setting-requests?status=open"))["items"]
    assert (seen["id"], seen["value"], seen["reason"]) == (asked["id"], "9000.00", "Fewer calls")
    assert places.host().get("/setting-requests").status_code == 403


def test_a_reason_is_kept_for_the_others_too(two) -> None:
    name = "pickup.staffed_window_hours"
    body = {"version": 0, "value": 72, "reason": "Shops asked for it"}
    ok(two[0].send("PUT", f"/settings/{name}", body))
    [kept] = ok(two[0].get(f"/settings/{name}/history"))["items"]
    assert (kept["reason"], kept["approved_by"]) == ("Shops asked for it", None)


def test_the_trail_has_no_typed_reason(two, query) -> None:
    ok(decide(two[1], ok(ask(two[0]))))
    trail = query("SELECT action, snapshot::text FROM audit_entry WHERE action LIKE 'setting.%'")
    assert {action for action, _ in trail} == {
        "setting.requested",
        "setting.changed",
        "setting.request_approved",
    }
    assert not any("Fewer calls" in snapshot for _, snapshot in trail)
