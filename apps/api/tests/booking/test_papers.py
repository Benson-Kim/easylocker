"""Nothing new begins without the papers the law asks for. What has begun is not stranded."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from uuid import uuid4

import pytest
from devdb.identity import Service, done, refusal
from devdb.places import EVERY_DAY, new_location, terms_of

from app.features.capacity.wiring import RELEASE_EXPIRED

LICENCE = "CA/NAT/2026/014"


class Files:
    """Two people of operations who keep the papers. Nothing is on file but what they add."""

    def __init__(self, market, query) -> None:
        self.market, self.query = market, query
        self.first, self.second = market.two_of_operations()

    @property
    def service(self) -> Service:
        return self.market.service

    @property
    def today(self) -> date:
        return self.service.clock.now().date()

    def throw_away(self, subject=None, kind=None) -> None:
        wanted = [f"subject_id = '{subject}'"] if subject else []
        wanted += [f"kind = '{kind}'"] if kind else []
        where = f" WHERE {' AND '.join(wanted)}" if wanted else ""
        self.query(f"DELETE FROM compliance_paper{where} RETURNING id")  # noqa: S608

    def paper(self, subject_kind, subject_id, kind, holder, days=365, start=-1, **more):
        return {
            "subject_kind": subject_kind,
            "subject_id": subject_id,
            "kind": kind,
            "number": f"N-{uuid4().hex[:12]}",
            "issuer": "The office",
            "holder_name": holder,
            "valid_from": (self.today + timedelta(days=start)).isoformat(),
            "valid_to": (self.today + timedelta(days=days)).isoformat(),
            "file_reference": "Folder 3, sheet 12",
            **more,
        }

    def add(self, body, person=None):
        return (person or self.first).send("POST", "/compliance-papers", body)

    def step(self, person, paper, name, **more):
        body = {"version": paper["version"], **more}
        return person.send("POST", f"/compliance-papers/{paper['id']}/{name}", body)

    def check(self, paper, how="asked_issuer", person=None):
        return self.step(person or self.second, paper, "check", how=how)

    def on_file(self, *paper, **more):
        return done(self.check(done(self.add(self.paper(*paper, **more)))))

    def licence(self, holder="EasyLocker", number=LICENCE, **more):
        operator = self.market.admin.organisation_id
        return self.on_file(
            "organisation", operator, "courier_licence", holder, number=number, **more
        )

    def permit(self, location, **more):
        return self.on_file("location", location, "business_permit", "EasyLocker", **more)


@pytest.fixture
def files(market, query) -> Files:
    return Files(market, query)


def reasons(quote) -> set[str]:
    return {item["reason"] for item in quote["missing"]}


def test_nobody_is_quoted_or_booked_without_a_licensed_carrier(market, files) -> None:
    seller, location = market.seller(), market.place()
    quote = market.quote(seller, location_id=location)
    body = market.booking(quote, {"kind": "POINT", "location_id": location})
    files.throw_away(kind="courier_licence")

    refused = seller.send("POST", "/parcels", body)
    assert refusal(refused) == (409, "no_licensed_carrier")
    bare = market.quote(seller, location_id=location)
    assert (bare["options"], "no_licensed_carrier" in reasons(bare)) == ([], True)

    files.licence()
    quote = market.quote(seller, location_id=location)
    named = [{"name": "EasyLocker", "licence_number": LICENCE}]
    assert quote["options"][0]["carriers"] == named
    body = market.booking(quote, {"kind": "POINT", "location_id": location})
    receipt = done(seller.send("POST", "/parcels", body))
    assert receipt["carriers"] == named
    assert done(seller.get(f"/parcels/{receipt['id']}"))["carriers"] == named


def test_a_licence_has_to_last_until_the_parcel_is_there(market, files) -> None:
    seller, location = market.seller(), market.place()
    files.throw_away(kind="courier_licence")
    ending = files.licence(days=2)
    assert market.quote(seller, location_id=location)["options"] == []

    files.licence(start=3, days=400)
    assert market.quote(seller, location_id=location)["options"]

    reason = {"reason": "Struck off, seen in the Gazette"}
    done(files.step(files.first, ending, "withdraw", **reason))
    assert market.quote(seller, location_id=location)["options"] == []


def test_a_parcel_on_its_way_goes_on_when_the_papers_end(trip, query) -> None:
    files = Files(trip.market, query)
    parcel, other = trip.book(), trip.book()
    trip.collected(parcel)
    files.throw_away()

    trip.hub_desk.take(parcel, trip.rider.holder)
    assert trip.hub_desk.sync() == [("APPLIED", None)]
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.shop.take(parcel, trip.rider.holder)
    trip.rider.sync(), trip.shop.sync()
    trip.road.work()
    trip.shop.fetch()
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    assert trip.road.status(parcel) == "DELIVERED"

    body = {"version": trip.road.parcel(other)["version"], "rider_id": trip.rider.holder.id}
    refused = trip.market.operations.send("POST", f"/parcels/{other}/rider", body)
    assert refusal(refused) == (409, "carrier_not_licensed")


def test_a_booked_parcel_does_not_lose_its_place_when_the_permit_ends(trip, query) -> None:
    files = Files(trip.market, query)
    parcel = trip.book()
    shop = trip.shop.holder.id
    kept = f"SELECT kind, expires_at IS NULL FROM capacity_hold WHERE location_id = '{shop}'"  # noqa: S608
    kept += " AND released_at IS NULL"
    service = trip.market.service
    service.clock.advance(timedelta(hours=25))
    trip.sign_staff_in()
    assert RELEASE_EXPIRED.run(service.kernel.transactions, service.clock) == 1
    files.throw_away(shop)

    trip.collected(parcel)
    assert query(kept) == [("reserved", True)]


def test_a_place_whose_permit_ends_takes_nothing_new_and_opens_again_by_itself(
    market, files
) -> None:
    seller, location = market.seller(), market.place()
    quote = market.quote(seller, location_id=location)
    body = market.booking(quote, {"kind": "POINT", "location_id": location})
    files.throw_away(location)

    assert refusal(seller.send("POST", "/parcels", body))[0] == 409
    shown = done(seller.get("/destinations"))["items"]
    assert location not in {item["id"] for item in shown}
    assert reasons(market.quote(seller, location_id=location)) == {"location_unavailable"}
    assert done(market.operations.get(f"/locations/{location}"))["status"] == "active"

    files.permit(location)
    assert market.quote(seller, location_id=location)["options"]


def test_two_people_cannot_agree_to_go_without_a_permit(market, files) -> None:
    location = done(files.first.send("POST", "/locations", new_location()))["id"]
    path = f"/locations/{location}"
    hours = {"version": 1, "weekly": EVERY_DAY, "exceptions": []}
    done(files.first.send("PUT", f"{path}/opening-hours", hours))
    done(files.first.send("PUT", f"{path}/terms", terms_of()))
    ask = {"version": 2, "reason": "The rest follows"}
    asked = done(files.first.send("POST", f"{path}/activation-requests", ask))
    assert asked["waived"] == ["hosting agreement"]

    files.throw_away(location)
    decide = f"/activation-requests/{asked['id']}/approve"
    refused = files.second.send("POST", decide, {"version": 1})
    assert refusal(refused) == (409, "cannot_be_waived")
    assert "business permit" in refused.json()["error"]["message"]
    again = files.first.send("POST", f"{path}/activation-requests", ask)
    assert refusal(again) == (409, "cannot_be_waived")

    files.permit(location)
    done(files.second.send("POST", decide, {"version": 1}))
    assert done(files.first.get(path))["status"] == "active"


def rider_of(market):
    rider = market.service.join(market.admin, "rider", name="Otieno James Ouma")
    market.service.fresh(market.admin)
    return rider, rider.session()["person"]["id"]


@pytest.fixture
def given(trip, query):
    """Tries to give a parcel to a rider whose papers are as the test says."""
    files = Files(trip.market, query)
    rider = trip.road.rider("Otieno James Ouma").holder.id
    trip.market.service.fresh(trip.market.admin)
    files.throw_away(rider)
    parcel = trip.book()

    def give():
        body = {"version": trip.road.parcel(parcel)["version"], "rider_id": rider}
        return trip.market.operations.send("POST", f"/parcels/{parcel}/rider", body)

    return files, rider, give


def missing(answer) -> list[str]:
    assert refusal(answer) == (409, "rider_papers_missing")
    found: list[str] = answer.json()["error"]["details"]["missing"]
    return found


def riding(files, rider, classes, holder="James Ouma"):
    return files.on_file("rider", rider, "riding_licence", holder, licence_classes=classes)


def insured(files, rider, kind="motorcycle", delivery=True, **more):
    vehicle = {
        "vehicle_kind": kind,
        "vehicle_registration": "KMDA 123B",
        "covers_delivery": delivery,
    }
    return files.on_file("rider", rider, "motor_insurance", "Boda Owner", **vehicle, **more)


def test_a_rider_needs_a_licence_and_an_insurance_for_deliveries(given) -> None:
    files, rider, give = given
    assert missing(give()) == ["riding_licence", "motor_insurance"]
    riding(files, rider, ["A3"])
    assert missing(give()) == ["motor_insurance"]
    insured(files, rider, delivery=False)
    assert missing(give()) == ["motor_insurance"]
    insured(files, rider)
    done(give())


@pytest.mark.parametrize(
    ("classes", "vehicle"),
    [(["B3"], "motorcycle"), (["A2"], "motorcycle"), (["A3"], "light_vehicle")],
)
def test_a_licence_for_another_class_of_vehicle_is_none(given, classes, vehicle) -> None:
    files, rider, give = given
    riding(files, rider, classes)
    insured(files, rider, vehicle)
    assert missing(give()) == ["licence_for_this_vehicle"]
    needs = done(files.first.get(f"/compliance-needs/rider/{rider}"))
    assert needs["stopped_by"] == ["licence_for_this_vehicle"]


def test_which_classes_count_is_a_setting_of_two_people(given) -> None:
    files, rider, give = given
    riding(files, rider, ["A2"])
    insured(files, rider)
    assert missing(give()) == ["licence_for_this_vehicle"]
    files.market.set("papers.motorcycle_classes", "A2,A3")
    done(give())


def test_who_cycles_or_walks_needs_neither(given) -> None:
    files, rider, give = given
    files.on_file("rider", rider, "no_motor", "Otieno James Ouma")
    needs = done(files.first.get(f"/compliance-needs/rider/{rider}"))
    assert ([item["kind"] for item in needs["items"]], needs["stopped_by"]) == (["no_motor"], [])
    done(give())


def test_a_paper_of_yesterday_counts_for_nothing(given) -> None:
    files, rider, give = given
    riding(files, rider, ["A3"])
    insured(files, rider, days=0)
    done(give())
    files.service.clock.advance(timedelta(days=1))
    files.market.operations = files.service.sign_in_again(files.market.operations)
    needs = done(files.market.operations.get(f"/compliance-needs/rider/{rider}"))
    assert [(item["kind"], item["in_force"]) for item in needs["items"]] == [
        ("riding_licence", True),
        ("motor_insurance", False),
    ]
    assert needs["stopped_by"] == ["motor_insurance"]


def test_nobody_checks_what_they_added(files) -> None:
    operator = files.market.admin.organisation_id
    files.throw_away(operator)
    body = files.paper("organisation", operator, "courier_licence", "EasyLocker Limited")
    paper = done(files.add(body))
    assert paper["status"] == "waiting"
    alone = files.check(paper, person=files.first)
    assert refusal(alone) == (403, "second_person_needed")
    assert refusal(files.check(paper, "original_seen")) == (409, "ask_the_issuer")
    needs = done(files.first.get(f"/compliance-needs/organisation/{operator}"))
    assert needs["stopped_by"] == ["courier_licence"]
    [licence] = [item for item in needs["items"] if item["kind"] == "courier_licence"]
    assert (licence["in_force"], licence["stops"], licence["waiting"]) == (False, True, 1)
    done(files.check(paper, "issuers_list"))


def test_nobody_keeps_their_own_papers(market, files) -> None:
    person = files.first
    body = {"full_name": "New Person", "phone": person.phone, "role": "rider"}
    done(market.service.fresh(market.admin).send("POST", market.admin.members, body))
    me = person.session()["person"]["id"]
    mine = files.paper("rider", me, "no_motor", "New Person")
    assert refusal(files.add(mine)) == (403, "about_yourself")
    third = market.service.join(market.admin, "operations")
    paper = done(files.add(mine, third))
    assert refusal(files.check(paper, person=person)) == (403, "about_yourself")


@pytest.mark.parametrize("name", ["Haraka Couriers Ltd", "EasyLocker Uganda", "Ltd"])
def test_a_licence_in_another_name_is_refused(files, name) -> None:
    operator = files.market.admin.organisation_id
    body = files.paper("organisation", operator, "courier_licence", name)
    assert refusal(files.add(body)) == (409, "other_name")


def test_a_number_counts_for_one_only(market, files) -> None:
    one, two = market.place(), market.place()
    files.throw_away(one), files.throw_away(two)
    waiting = [
        done(
            files.add(
                files.paper("location", place, "business_permit", "EasyLocker", number=number)
            )
        )
        for place, number in ((one, "UBP 2026-77 a"), (two, "ubp/2026/77A"))
    ]
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(files.check, waiting))
    assert sorted(answer.status_code for answer in answers) == [200, 409]
    [lost] = [answer for answer in answers if answer.status_code == 409]
    assert lost.json()["error"]["code"] == "number_used_elsewhere"

    kept = next(done(answer) for answer in answers if answer.status_code == 200)
    renewed = files.paper(
        "location", kept["subject_id"], "business_permit", "EasyLocker", number="UBP-2026-77-A"
    )
    done(files.check(done(files.add(renewed))))


def test_what_makes_no_sense_is_refused(files, market) -> None:
    operator, place = market.admin.organisation_id, market.place()
    seller = market.seller().organisation_id
    bad = [
        (("organisation", operator, "courier_licence", "EasyLocker"), {"days": -5}, 422),
        (("location", place, "courier_licence", "EasyLocker"), {}, 422),
        (("organisation", seller, "courier_licence", "Mama Mboga"), {}, 404),
        (("rider", str(uuid4()), "no_motor", "Nobody Known"), {}, 404),
        (("location", place, "business_permit", "EasyLocker"), {"number": "--"}, 422),
        (("location", place, "business_permit", "EasyLocker"), {"licence_classes": ["A3"]}, 422),
    ]
    for paper, more, status in bad:
        assert files.add(files.paper(*paper, **more)).status_code == status, (paper, more)
    for link in ("https://drive.example/x", "www.example.com/x", "scans@example.com"):
        body = files.paper("location", place, "business_permit", "EasyLocker", file_reference=link)
        assert refusal(files.add(body)) == (422, "no_links")


def test_numbers_and_names_stay_in_the_file(market, files, query) -> None:
    rider, rider_id = rider_of(market)
    files.throw_away(rider_id)
    number = "DL-99887766"
    paper = files.on_file(
        "rider", rider_id, "riding_licence", "James Ouma", licence_classes=["A3"], number=number
    )
    listed = done(files.first.get(f"/compliance-papers?subject_id={rider_id}"))["items"]
    assert [item["number"] for item in listed] == ["…766"]
    assert "holder_name" not in listed[0]
    whole = done(files.second.get(f"/compliance-papers/{paper['id']}"))
    assert (whole["number"], whole["holder_name"]) == (number, "James Ouma")

    trail = query("SELECT action, snapshot::text FROM audit_entry WHERE action LIKE 'compliance%'")
    assert ("compliance.paper_read") in {action for action, _ in trail}
    trail += query("SELECT id::text, coalesce(response::text, '') FROM idempotency_record")
    assert not any("99887766" in kept or "Ouma" in kept for _, kept in trail)
    for person in (rider, market.seller(), market.service.join(market.admin, "support")):
        assert person.get(f"/compliance-papers/{paper['id']}").status_code == 403


def test_a_repeated_request_gets_the_paper_again(market, files) -> None:
    body, key = (
        files.paper("organisation", market.admin.organisation_id, "courier_licence", "EasyLocker"),
        str(uuid4()),
    )
    first, again = (files.first.send("POST", "/compliance-papers", body, key=key) for _ in range(2))
    assert done(again) | {"as_of": 0} == done(first) | {"as_of": 0}
    assert again.headers["Idempotency-Replayed"] == "true"


def test_what_ends_soon_has_somebody_who_sees_to_it(market, files) -> None:
    files.throw_away()
    place = market.place()
    files.throw_away(place)
    ending = files.permit(place, days=20)
    files.licence(days=300)

    def listed(state):
        found = done(files.first.get(f"/compliance-papers?state={state}"))["items"]
        return {item["id"] for item in found}

    assert ending["id"] in listed("ending")
    owner = files.second.session()["person"]["id"]
    path = f"/compliance-papers/{ending['id']}/owner"
    body = {"version": ending["version"], "owner_id": owner}
    done(files.first.send("PUT", path, body))
    support = market.service.join(market.admin, "support").session()["person"]["id"]
    wrong = {"version": ending["version"] + 1, "owner_id": support}
    assert refusal(files.first.send("PUT", path, wrong)) == (422, "not_a_keeper")

    files.permit(place, start=21, days=400)
    assert ending["id"] not in listed("ending")


def test_a_licence_is_looked_up_again_every_week(market, files) -> None:
    files.throw_away(kind="courier_licence")
    paper = files.licence()
    path = "/compliance-papers?state=unconfirmed"
    assert done(files.first.get(path))["items"] == []
    files.service.clock.advance(timedelta(days=7))
    first = files.service.sign_in_again(files.first)
    [late] = done(first.get(path))["items"]
    assert late["id"] == paper["id"]
    done(files.step(first, paper, "confirm", how="issuers_list"))
    assert done(first.get(path))["items"] == []
