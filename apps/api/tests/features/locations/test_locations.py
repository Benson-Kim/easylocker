import json
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.places import EVERY_DAY, HOSTING, SIZE, Places, new_location, terms_of
from sqlalchemy import event

from app.features.locations.commands import LocationStep
from app.features.locations.fakes import NothingMissing
from app.features.locations.wiring import location_commands
from app.shared.access import Permission
from app.shared.errors import AppError

FITS = "length_mm={length_mm}&width_mm={width_mm}&height_mm={height_mm}&weight_g={weight_g}"
VECTORS = Path(__file__).parents[5] / "packages/rules/vectors/parcel_fit"


def ids(answer: Any) -> set[str]:
    assert answer.status_code == 200, answer.text
    return {item["id"] for item in answer.json()["items"]}


def test_a_new_location_is_planned_and_belongs_to_its_host(places: Places) -> None:
    host = places.host()

    location = places.register(host)

    assert (location["status"], location["version"]) == ("planned", 1)
    assert location["organisation_id"] == host.organisation_id
    assert location["as_of"]
    assert host.get(f"/locations/{location['id']}").json()["address"] == "Tom Mboya Street"


@pytest.mark.parametrize(
    "extra",
    [
        {"status": "active"},
        {"organisation_id": str(uuid4())},
        {"version": 7},
        {"contract_id": str(uuid4())},
        {"last_contact_at": "2030-01-15T09:00:00Z"},
    ],
)
def test_mass_assignment_is_refused(places: Places, extra: dict[str, Any]) -> None:
    host = places.host()
    location = places.register(host)
    path = f"/locations/{location['id']}"

    assert host.send("POST", "/locations", new_location(**extra)).status_code == 422
    changes = {"version": 1, "name": "New name", **extra}
    if "version" not in extra:
        assert host.send("PATCH", path, changes).status_code == 422
    assert host.get(path).json()["name"] == location["name"]


def test_a_host_cannot_register_for_another_organisation(places: Places) -> None:
    other = places.host().organisation_id
    body = new_location(host_organisation_id=other)

    assert places.host().send("POST", "/locations", body).status_code == 403
    by_staff = places.operations().send("POST", "/locations", body)
    assert (by_staff.status_code, by_staff.json()["organisation_id"]) == (201, other)


def test_an_organisation_that_does_not_exist_cannot_host(places: Places) -> None:
    body = new_location(host_organisation_id=str(uuid4()))

    assert places.operations().send("POST", "/locations", body).status_code == 404


def test_cross_organisation_matrix(places: Places) -> None:
    location = places.register(places.host())
    path = f"/locations/{location['id']}"
    everything = HOSTING | {
        Permission.LOCATIONS_ACTIVATE,
        Permission.LOCATIONS_OPERATE,
        Permission.LOCATIONS_MAINTAIN,
        Permission.POINT_TERMS_MANAGE,
    }
    stranger = places.person(everything)
    attempts = [
        ("GET", path, None),
        ("GET", f"{path}/opening-hours", None),
        ("GET", f"{path}/terms", None),
        ("GET", f"{path}/occupancy", None),
        ("GET", f"{path}/holds", None),
        ("PATCH", path, {"version": 1, "name": "Mine now"}),
        ("PUT", f"{path}/opening-hours", {"version": 1, "weekly": EVERY_DAY, "exceptions": []}),
        ("PUT", f"{path}/terms", terms_of()),
        ("POST", f"{path}/activate", {"version": 1}),
        ("POST", f"{path}/activation-requests", {"version": 1, "reason": "Mine"}),
        ("POST", f"{path}/drain", {"version": 1}),
        ("POST", f"{path}/report-fault", {"version": 1}),
        ("POST", f"{path}/clear-fault", {"version": 1}),
    ]

    for method, target, body in attempts:
        answer = stranger.get(target) if method == "GET" else stranger.send(method, target, body)
        assert answer.status_code == 404, (method, target)

    assert ids(stranger.get("/locations")) == set()
    assert places.operations().get(path).json() == {
        **location,
        "as_of": places.operations().get(path).json()["as_of"],
    }


def test_a_host_cannot_do_what_operations_does(places: Places) -> None:
    host = places.host()
    path = f"/locations/{places.register(host)['id']}"

    for method, target, body in (
        ("PUT", "terms", terms_of(max_parcels=1000)),
        ("POST", "activate", {"version": 1}),
        ("POST", "activation-requests", {"version": 1, "reason": "Open us"}),
        ("POST", "drain", {"version": 1}),
        ("POST", "report-fault", {"version": 1}),
    ):
        assert host.send(method, f"{path}/{target}", body).status_code == 403


def test_stale_write_409(places: Places) -> None:
    host = places.host()
    path = f"/locations/{places.register(host)['id']}"
    assert host.send("PATCH", path, {"version": 1, "name": "First"}).status_code == 200

    stale = host.send("PATCH", path, {"version": 1, "name": "Second"})

    assert stale.status_code == 409
    assert stale.json()["error"]["clash"]["values"]["name"] == "First"
    assert stale.json()["error"]["reference"]
    assert host.get(path).json()["name"] == "First"


def test_a_repeated_registration_returns_the_same_location(places: Places) -> None:
    host, body = places.host(), new_location()

    first = host.send("POST", "/locations", body, key="k" * 20)
    again = host.send("POST", "/locations", body, key="k" * 20)

    assert first.json()["id"] == again.json()["id"]
    assert len(ids(host.get("/locations"))) == 1


def test_a_change_keeps_what_was_not_sent(places: Places) -> None:
    host = places.host()
    location = places.register(host, landmark="Next to the bank")
    path = f"/locations/{location['id']}"

    changed = host.send("PATCH", path, {"version": 1, "landmark": None}).json()

    assert changed["landmark"] is None
    assert (changed["name"], changed["max_parcel"]) == (location["name"], location["max_parcel"])
    assert host.send("PATCH", path, {"version": 2, "name": None}).status_code == 422
    assert host.send("PATCH", path, {"version": 2}).status_code == 422


def test_activation_needs_records_hours_and_terms(places: Places) -> None:
    location = places.register(places.host())
    path = f"/locations/{location['id']}/activate"

    answer = places.operations().send("POST", path, {"version": 1})

    assert (answer.status_code, answer.json()["error"]["code"]) == (409, "location_not_ready")
    step = LocationStep(UUID(location["id"]), 1)
    with pytest.raises(AppError, match=r"opening hours, point terms"):
        places.run(lambda uow: location_commands(uow, NothingMissing()).activate(step))


def test_faults_close_a_location_until_they_are_cleared(places: Places) -> None:
    location = places.ready()
    path, staff = f"/locations/{location['id']}", places.operations()

    faulty = staff.send("POST", f"{path}/report-fault", {"version": location["version"]}).json()
    refused = staff.send("POST", f"{path}/report-fault", {"version": faulty["version"]})
    cleared = staff.send("POST", f"{path}/clear-fault", {"version": faulty["version"]}).json()

    assert (faulty["status"], refused.status_code) == ("fault", 409)
    assert cleared["status"] == "active"


def test_filters_run_in_the_database_and_pages_do_not_overlap(places: Places) -> None:
    host = places.host()
    desk = places.register(host, kind="desk", area="Westlands")["id"]
    points = set()
    for _ in range(4):
        places.clock.advance(timedelta(seconds=1))
        points.add(places.register(host)["id"])

    assert ids(host.get("/locations?kind=desk")) == {desk}
    assert ids(host.get("/locations?area=%20westLANDS")) == {desk}
    assert ids(host.get("/locations?status=active")) == set()
    seen, cursor = [], ""
    while cursor is not None:
        page = host.get(f"/locations?kind=point&limit=3{cursor and f'&cursor={cursor}'}").json()
        assert len(page["items"]) <= 3
        seen += [item["id"] for item in page["items"]]
        cursor = page["next_cursor"]
    assert len(seen) == 4
    assert set(seen) == points


def test_a_page_reads_only_its_own_rows(places: Places) -> None:
    host = places.host()
    for _ in range(5):
        places.register(host)
    statements: list[tuple[str, int]] = []
    engine = places.client.app.state.kernel.engine  # type: ignore[attr-defined]

    def note(_c: Any, cursor: Any, statement: str, *_: Any) -> None:
        if "FROM location" in statement:
            statements.append((statement, cursor.rowcount))

    event.listen(engine, "after_cursor_execute", note)
    host.get("/locations?limit=2")

    assert [rows for _, rows in statements] == [3]


@pytest.mark.parametrize(
    ("minutes", "is_open"), [(-1, False), (0, True), (8 * 60 - 1, True), (8 * 60, False)]
)
def test_open_now_uses_the_location_s_own_clock(
    places: Places, minutes: int, is_open: bool
) -> None:
    """The clock starts on a Tuesday at 12:00 in Nairobi and 09:00 in London."""
    host = places.host()
    tuesday = [{"weekday": 1, "opens": "09:00", "closes": "17:00"}]
    nairobi = places.ready(host, weekly=tuesday)["id"]
    london = places.ready(host, weekly=tuesday, timezone="Europe/London")["id"]

    places.clock.advance(timedelta(minutes=minutes))

    found = ids(host.get("/locations?open_now=true"))
    assert (london in found) == is_open
    assert (nairobi in found) == (minutes < 5 * 60)


def test_an_exception_replaces_the_day(places: Places) -> None:
    host = places.host()
    location = places.ready(host)
    path = f"/locations/{location['id']}/opening-hours"
    closed = {"on_date": "2030-01-15"}
    body = {"version": location["version"], "weekly": EVERY_DAY, "exceptions": [closed]}

    assert host.send("PUT", path, body).status_code == 200

    assert ids(host.get("/locations?open_now=true")) == set()
    places.clock.advance(timedelta(days=1))
    assert ids(host.get("/locations?open_now=true")) == {location["id"]}


@pytest.mark.parametrize(
    "weekly",
    [
        [{"weekday": 7, "opens": "09:00", "closes": "17:00"}],
        [{"weekday": 1, "opens": "17:00", "closes": "09:00"}],
        [
            {"weekday": 1, "opens": "09:00", "closes": "13:00"},
            {"weekday": 1, "opens": "12:59", "closes": "17:00"},
        ],
    ],
)
def test_impossible_hours_are_refused(places: Places, weekly: Any) -> None:
    host = places.host()
    path = f"/locations/{places.register(host)['id']}/opening-hours"

    answer = host.send("PUT", path, {"version": 1, "weekly": weekly, "exceptions": []})

    assert answer.status_code == 422


def fit_cases() -> list[Any]:
    cases = []
    for name in ("fits.json", "does_not_fit.json"):
        for case in json.loads((VECTORS / name).read_text())["cases"]:
            cases.append(pytest.param(case["input"], case["expected"] == [], id=case["name"]))
    return cases


def test_sql_fit_follows_the_shared_rule(places: Places) -> None:
    host = places.host()
    for case in fit_cases():
        sent, fits = case.values
        location = places.register(host, max_parcel=sent["limit"])["id"]

        found = ids(host.get(f"/locations?limit=100&{FITS.format(**sent['parcel'])}"))

        assert (location in found) == fits, case.id


def test_half_a_size_is_refused(places: Places) -> None:
    assert places.host().get("/locations?length_mm=100").status_code == 422
    assert places.host().get("/locations?length_mm=99999999999").status_code == 422


def test_terms_are_versioned_and_in_whole_shillings(places: Places) -> None:
    host, staff = places.host(), places.operations()
    path = f"/locations/{places.register(host)['id']}/terms"

    assert host.get(path).status_code == 404
    first = staff.send("PUT", path, terms_of(commission="20.00"))
    stale = staff.send("PUT", path, terms_of(commission="1.00"))
    second = staff.send("PUT", path, terms_of(1, commission="25.00"))

    assert first.json()["agreed"]["commission"] == {"amount": "20.00", "currency": "KES"}
    assert (stale.status_code, second.json()["version"]) == (409, 2)
    assert host.get(path).json()["agreed"]["commission"]["amount"] == "25.00"
    for bad in ("-1", "1.005", "20.50", "NaN"):
        assert staff.send("PUT", path, terms_of(2, commission=bad)).status_code == 422


def test_a_location_must_fit_its_kind_of_size(places: Places) -> None:
    body = new_location(max_parcel={**SIZE, "weight_g": 0})

    assert places.host().send("POST", "/locations", body).status_code == 422
