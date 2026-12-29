from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from devdb.places import Places

from app.features.settings.domain.registry import REGISTRY
from app.features.settings.domain.values import DayList, InvalidSettingValue, SupportPhone
from app.features.settings.fakes import InMemorySettings
from app.features.settings.queries import (
    CAPACITY_RESERVATION_HOURS,
    EVERYWHERE,
    Placement,
    SqlSettingValues,
)
from app.shared.access import Permission
from app.shared.errors import AppError

HOURS = "capacity.reservation_hours"


def change(value: object, version: int = 0, **more: object) -> dict[str, object]:
    return {"version": version, "value": value, **more}


def hours_at(places: Places, placement: Placement = EVERYWHERE) -> int:
    now = places.clock.now()
    return places.run(
        lambda uow: SqlSettingValues(uow.session).value(CAPACITY_RESERVATION_HOURS, now, placement)
    )


def test_unknown_setting_refused(places: Places) -> None:
    staff = places.operations()

    assert staff.get("/settings/pricing.free_for_all").status_code == 404
    answer = staff.send("PUT", "/settings/pricing.free_for_all", change(1))
    assert (answer.status_code, answer.json()["error"]["code"]) == (404, "unknown_setting")


@pytest.mark.parametrize("value", [0, 337, "24", 1.5, True, None])
def test_value_outside_the_rule_is_refused(places: Places, value: object) -> None:
    answer = places.operations().send("PUT", f"/settings/{HOURS}", change(value))

    assert answer.status_code == 422
    assert hours_at(places) == 24


def test_a_change_takes_effect_at_its_date(places: Places) -> None:
    staff = places.operations()
    tomorrow = (places.clock.now() + timedelta(days=1)).isoformat()

    answer = staff.send("PUT", f"/settings/{HOURS}", change(48, effective_from=tomorrow))

    assert (answer.status_code, answer.json()["value"], answer.json()["version"]) == (200, 24, 1)
    places.clock.advance(timedelta(days=1) - timedelta(seconds=1))
    assert hours_at(places) == 24
    places.clock.advance(timedelta(seconds=1))
    assert hours_at(places) == 48


def test_a_setting_cannot_change_in_the_past(places: Places) -> None:
    yesterday = (places.clock.now() - timedelta(days=1)).isoformat()

    answer = places.operations().send(
        "PUT", f"/settings/{HOURS}", change(48, effective_from=yesterday)
    )

    assert (answer.status_code, answer.json()["error"]["code"]) == (422, "effective_in_the_past")


def test_the_narrowest_scope_wins(places: Places) -> None:
    staff, organisation, location = places.operations(), uuid4(), uuid4()
    for value, scope in (
        (10, {}),
        (20, {"organisation_id": str(organisation)}),
        (30, {"location_id": str(location)}),
    ):
        assert staff.send("PUT", f"/settings/{HOURS}", change(value, **scope)).status_code == 200

    assert hours_at(places) == 10
    assert hours_at(places, Placement(organisation)) == 20
    assert hours_at(places, Placement(organisation, location)) == 30
    assert hours_at(places, Placement(uuid4(), uuid4())) == 10


def test_a_platform_setting_cannot_differ_by_organisation(places: Places) -> None:
    body = change(20, organisation_id=str(uuid4()))

    answer = places.operations().send("PUT", "/settings/pricing.quote_valid_minutes", body)

    assert (answer.status_code, answer.json()["error"]["code"]) == (422, "scope_not_allowed")


def test_a_stale_change_returns_409_with_the_current_value(places: Places) -> None:
    staff = places.operations()
    staff.send("PUT", f"/settings/{HOURS}", change(48))

    answer = staff.send("PUT", f"/settings/{HOURS}", change(12))

    assert answer.status_code == 409
    assert answer.json()["error"]["clash"]["values"]["value"] == 48
    assert hours_at(places) == 48


def test_only_staff_with_the_permission_may_read_or_change(places: Places) -> None:
    reader = places.person(everywhere={Permission.SETTINGS_READ})

    assert reader.get("/settings").status_code == 200
    assert reader.send("PUT", f"/settings/{HOURS}", change(48)).status_code == 403
    assert places.host().get("/settings").status_code == 403
    own_only = places.person({Permission.SETTINGS_READ, Permission.SETTINGS_MANAGE})
    assert own_only.send("PUT", f"/settings/{HOURS}", change(48)).status_code == 403


def test_every_setting_is_listed_and_says_whether_it_is_used(places: Places) -> None:
    items = places.operations().get("/settings").json()["items"]

    assert [item["name"] for item in items] == list(REGISTRY)
    used = {item["name"] for item in items if item["in_use"]}
    grants = {name for name in REGISTRY if name.startswith("grants.")} - {"grants.code_length"}
    custody = {name for name in REGISTRY if name.startswith("custody.")}
    windows = {name for name in REGISTRY if name.startswith("pickup.")} - {
        "pickup.expiry_grace_minutes"
    }
    watch = {name for name in REGISTRY if name.startswith("watch.")}
    paying = {name for name in REGISTRY if name.startswith("pay_on_delivery.")}
    messages = {name for name in REGISTRY if name.startswith("messages.")}
    riders = {name for name in REGISTRY if name.startswith("riders.")}
    papers = {name for name in REGISTRY if name.startswith("papers.")}
    visits = {name for name in REGISTRY if name.startswith("visits.")} - {
        "visits.further_parcel_addition"
    }
    assert (
        used
        == custody
        | windows
        | grants
        | paying
        | watch
        | riders
        | messages
        | visits
        | papers
        | {
            HOURS,
            "bookings.per_person_per_minute",
            "bookings.per_seller_per_minute",
            "bookings.prepay_refusals_per_day",
            "approvals.valid_hours",
            "staff.day_looks_at_most",
            "staff.day_looks_told_after",
            "holds.agree_within_hours",
            "holds.review_every_hours",
            "terms.notice_days",
            "claims.decide_within_days",
            "claims.pay_within_days",
            "claims.alarm_after_days",
            "claims.wall_after_days",
            "claims.missing_after_hours",
            "claims.lost_after_working_days",
            "claims.sellers_tell_within_days",
            "invitations.valid_days",
            "staff.fresh_minutes",
            "staff.idle_minutes",
            "staff.looks_at_most",
            "staff.looks_told_after",
            "delivery.attempt_limit",
            "delivery.refused_goes_back_minutes",
            "delivery.hours_between_attempts",
            "delivery.left_early_counts",
            "devices.hear_within_hours",
            "points.terms_notice_days",
            "liability.cap_amount",
            "locations.interim_activation",
            "pricing.currency",
            "pricing.quote_valid_minutes",
            "sellers.max_declared_value",
            "sellers.parcels_per_day",
            "sellers.staffed_first_parcels",
        }
    )


def test_history_is_kept_and_paged(places: Places) -> None:
    staff = places.operations()
    for version in range(3):
        staff.send("PUT", f"/settings/{HOURS}", change(10 + version, version))
        places.clock.advance(timedelta(minutes=1))

    first = staff.get(f"/settings/{HOURS}/history?limit=2").json()
    rest = staff.get(f"/settings/{HOURS}/history?limit=2&cursor={first['next_cursor']}").json()

    assert [item["value"] for item in first["items"] + rest["items"]] == [12, 11, 10]


def test_the_fake_answers_like_the_real_one(places: Places) -> None:
    fake, location = InMemorySettings(), UUID(int=5)
    now = places.clock.now()

    assert fake.value(CAPACITY_RESERVATION_HOURS, now, Placement(None, location)) == hours_at(
        places, Placement(None, location)
    )


def test_every_default_obeys_its_own_rule() -> None:
    for key in REGISTRY.values():
        key.parse(key.default)
        with pytest.raises(AppError):
            key.parse(object())


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("0712 345 678", "0712345678"),
        ("+254 712 345678", "0712345678"),
        ("254712345678", "0712345678"),
        ("0800 123 456", "0800123456"),
        ("", ""),
    ],
)
def test_a_support_number_is_kept_as_people_dial_it(typed, kept) -> None:
    assert SupportPhone().parse(typed) == kept


@pytest.mark.parametrize("typed", ["*000#", "12", "+40712345678", "0712345678 or 0722", 5, None])
def test_what_people_cannot_dial_is_no_support_number(typed) -> None:
    with pytest.raises(InvalidSettingValue):
        SupportPhone().parse(typed)


@pytest.mark.parametrize("typed", ["12-25 02-29 2027-03-26", ""])
def test_closed_days_are_dates(typed) -> None:
    assert DayList().parse(typed) == typed


@pytest.mark.parametrize("typed", ["25-12", "2027-02-29", "Christmas", "12/25", 1, "12-25 " * 80])
def test_what_is_no_date_is_no_closed_day(typed) -> None:
    with pytest.raises(InvalidSettingValue):
        DayList().parse(typed)
