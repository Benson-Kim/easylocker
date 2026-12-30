"""A claim for a parcel: whoever tells of it, it is one; whoever decides does not pay; and what is
paid once is never paid again."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from time import sleep
from uuid import UUID, uuid4

import pytest
from devdb.identity import done, moment, refusal
from devdb.together import at_once
from devdb.written import without_random
from sqlalchemy import text

from app.features.claims.adapters import SqlClaims
from app.features.claims.domain.kinds import Part
from app.features.claims.wiring import claim_commands, payable_now
from app.features.identity.domain.notices import Notice
from app.jobs import JOBS
from app.partners.claiming_for import CLAIM_PARTNERS, ParcelsShownWithClaims
from app.shared.jobs import job_context
from device_sim.payloads import HolderRef


class Claims:
    def __init__(self, trip) -> None:
        self.trip = trip
        self.fresh()

    def fresh(self) -> None:
        self.trip.sign_staff_in()
        market = self.trip.market
        self.support, self.other_support = self.trip.support(), self.trip.support()
        self.finance, self.payer, self.other_finance = (
            market.service.join(market.admin, "finance") for _ in range(3)
        )
        self.operations = market.operations

    def after(self, **time):
        self.trip.clock.advance(timedelta(**time))
        self.fresh()
        self.trip.seller = self.trip.market.service.sign_in_again(self.trip.seller)

    def tell(self, parcel, kind="lost", person=None):
        body = {"parcel_id": parcel, "kind": kind, "note": "It never came"}
        return (person or self.trip.seller).send("POST", "/own-claims", body)

    def told_us(self, parcel, side="buyer", kind="lost", person=None):
        body = {"parcel_id": parcel, "kind": kind, "note": "Called about it", "side": side}
        return (person or self.support).send("POST", "/claims", body)

    def read(self, claim, person=None):
        return done((person or self.support).get(f"/claims/{claim['id']}"))

    def step(self, name, claim, person, **more):
        version = self.read(claim)["version"]
        body = {"version": version, "note": "Looked at the papers", **more}
        return person.send("POST", f"/claims/{claim['id']}/{name}", body)

    def prepare(self, claim, person=None, proven="4000", **more):
        body = {
            "version": self.read(claim)["version"],
            "proven": proven,
            "terms_of": "ours",
            "reason": "Lost between the hub and the shop",
            **more,
        }
        path = f"/claims/{claim['id']}/prepare"
        return (person or self.support).send("POST", path, body)

    def ready(self, claim):
        return done(self.step("papers", claim, self.support))

    def approved(self, claim, **more):
        self.ready(claim)
        done(self.prepare(claim, **more))
        return done(self.step("decide", claim, self.finance))

    def pay(self, claim, part="goods", reference="SGH7X2K9QP", person=None):
        body = {
            "version": self.read(claim)["version"],
            "part": part,
            "reference": reference,
            "paid_at": self.trip.clock.now().isoformat(),
        }
        return (person or self.payer).send("POST", f"/claims/{claim['id']}/paid", body)

    def payable(self, claim):
        with self.trip.market.service.kernel.transactions.sessions() as session:
            return payable_now(session, CLAIM_PARTNERS, UUID(claim["id"]))

    def confirmed(self, claim, part, reference):
        """As the payments feature says it once the provider confirmed."""
        kernel = self.trip.market.service.kernel
        with kernel.transactions.begin(job_context(kernel.clock)) as uow:
            commands = claim_commands(uow, CLAIM_PARTNERS)
            commands.paid(UUID(claim["id"]), part, reference, kernel.clock.now())

    def run(self, name):
        [job] = [job for job in JOBS if job.name == name]
        return job.run(self.trip.market.service.kernel.transactions, self.trip.clock)

    def told(self, kind):
        self.trip.road.work()
        service = self.trip.market.service
        service.deliver_codes()
        heard = [phone for phone, notice in service.phone.notices if notice is kind]
        service.phone.notices.clear()
        return set(heard)


@pytest.fixture
def claims(trip) -> Claims:
    return Claims(trip)


def test_a_lost_parcel_is_paid_by_somebody_else_than_who_decided(trip, claims, query) -> None:
    parcel = trip.at_hub(trip.book(declared_value="8000.00"))
    mine = done(claims.tell(parcel))
    assert (mine["status"], mine["goods"]) == ("open", None)
    done(claims.ready(mine) and claims.prepare(mine, proven="7000"))
    seen = done(trip.seller.get("/own-claims"))["items"][0]
    assert (seen["goods"], seen["reason"]) == (None, None)
    for _ in range(2):
        assert claims.step("decide", mine, claims.support).status_code == 403
        assert claims.step("decide", mine, claims.operations).status_code == 403
        assert refusal(claims.pay(mine)) == (409, "nothing_to_pay")
    done(claims.step("decide", mine, claims.finance))
    assert trip.road.status(parcel) == "LOST"
    assert trip.seller.phone in claims.told(Notice.CLAIM_ANSWERED)

    seen = done(trip.seller.get("/own-claims"))["items"][0]
    limit = Decimal(seen["limit_at_booking"])
    assert Decimal(seen["goods"]) == min(limit, Decimal(7000))
    assert Decimal(seen["price"]) == Decimal(trip.road.parcel(parcel)["price"]["total"])
    for _ in range(2):
        assert refusal(claims.pay(mine, person=claims.finance)) == (403, "other_person_pays")
    done(claims.pay(mine))
    assert refusal(claims.pay(mine, "price")) == (409, "reference_used")
    done(claims.pay(mine, "price", "SGH7X2K9QQ"))
    assert claims.read(mine)["status"] == "paid"
    assert claims.payable(mine) is None
    private = ("never came", "between the hub", "Looked at")
    trail = query("SELECT snapshot::text FROM audit_entry") + query(
        "SELECT coalesce(response::text, '') FROM idempotency_record"
    )
    for words in private:
        assert not any(words in without_random(kept) for (kept,) in trail), words


def test_seller_and_buyer_are_on_one_claim(trip, claims) -> None:
    parcel = trip.at_hub(trip.book())
    first = done(claims.told_us(parcel))
    second = done(claims.tell(parcel))
    assert first["id"] == second["id"]
    claims.approved(first)
    done(claims.pay(first))
    again = done(claims.told_us(parcel))
    assert (again["id"], again["status"]) == (first["id"], "approved")
    assert (again["look_because"], again["buyer_told"]) == ("told_after_payment", True)
    assert claims.payable(first).left.keys() == {Part.PRICE}
    listed = done(claims.support.get(f"/claims?parcel_id={parcel}"))["items"]
    assert len(listed) == 1


def test_a_buyer_who_paid_the_seller_is_not_forgotten(trip, claims) -> None:
    trip.take_pay_on_delivery()
    parcel = trip.at_point(trip.book(pay_on_delivery="1500.00"))
    trip.paid_by_word(parcel, trip.shop)
    claim = done(claims.told_us(parcel))
    claims.approved(claim)
    trip.chase()
    waiting = done(claims.support.get("/pay-on-delivery?to_settle=true"))["items"]
    assert [one["parcel_id"] for one in waiting] == [parcel]


def test_nobody_is_charged_and_nobody_paid_while_somebody_objects(trip, claims, desk) -> None:
    parcel, victim = trip.at_point(trip.book()), trip.road.rider()
    done(desk.correct(parcel, victim.holder))
    claims.fresh()
    claim = done(claims.tell(parcel))
    assert claims.read(claim)["answers"] == {
        "kind": "RIDER",
        "id": victim.holder.id,
        "is_disputed": False,
    }
    [put_down] = done(victim.person.get("/account/corrections"))["items"]
    done(victim.person.send("POST", f"/custody-corrections/{put_down['id']}/objection"))
    assert claims.read(claim)["answers"] == {"kind": None, "id": None, "is_disputed": True}
    with trip.market.service.kernel.transactions.sessions() as session:
        assert ParcelsShownWithClaims(session).who_answers(UUID(parcel)).id is None

    claims.approved(claim)
    assert claims.payable(claim) is None
    for _ in range(2):
        assert refusal(claims.pay(claim)) == (409, "claim_in_doubt")
    claims.confirmed(claim, Part.GOODS, "SENT-BEFORE")
    seen = claims.read(claim)
    assert [one["reference"] for one in seen["paid"]] == ["SENT-BEFORE"]
    assert seen["look_because"] == "paid_in_doubt"
    assert refusal(claims.step("looked", claim, claims.finance)) == (403, "third_person_needed")
    done(claims.step("looked", claim, claims.other_finance))


def test_a_parcel_on_hold_is_not_given_up(trip, claims) -> None:
    parcel = trip.at_hub(trip.book())
    claim = done(claims.tell(parcel))
    claims.ready(claim)
    done(claims.prepare(claim))
    body = {"scope": "parcel", "subject_id": parcel, "grounds": "drugs", "note": "A smell"}
    done(claims.support.send("POST", "/holds", body))
    for _ in range(2):
        assert refusal(claims.step("decide", claim, claims.finance)) == (409, "parcel_on_hold")
    assert claims.read(claim)["status"] == "prepared"


def test_the_limit_and_terms_are_those_of_the_booking(trip, claims, query) -> None:
    parcel = trip.at_hub(trip.book(declared_value="8000.00"))
    before = trip.road.parcel(parcel)["liability_cap"]
    trip.clock.advance(timedelta(minutes=1))
    trip.market.set("liability.cap_amount", "1000.00")
    claim = done(claims.tell(parcel))
    seen = claims.read(claim)
    assert Decimal(seen["limit_at_booking"]) == Decimal(before["amount"])
    assert [(seen["terms_id"],)] == query("SELECT id::text FROM terms WHERE number = 1")


def test_damage_found_at_home_is_told_later(trip, claims) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    claims.after(days=20)
    claim = done(claims.tell(parcel, "damaged"))
    claims.approved(claim, proven="900")
    assert trip.road.status(parcel) == "DELIVERED"
    assert claims.payable(claim) is not None

    late = trip.at_point(trip.book())
    trip.shop.enter(late, trip.road.code(late, "handover"))
    trip.shop.sync()
    claims.after(days=190)
    for _ in range(2):
        assert refusal(claims.tell(late, "damaged")) == (409, "call_about_it")
    done(claims.told_us(late, "seller", "damaged"))


def test_what_our_side_did_wrong_takes_two_and_the_owner_hears(trip, claims) -> None:
    parcel = trip.at_hub(trip.book(declared_value="8000.00"))
    claim = done(claims.tell(parcel))
    claims.ready(claim)
    grave = {"no_limit": "theft_by_our_side", "proven": "7000"}
    assert refusal(claims.prepare(claim, **grave)) == (422, "evidence_needed")
    done(claims.prepare(claim, evidence="Film of 14 January", **grave))
    assert trip.market.admin.phone in claims.told(Notice.GRAVE_CLAIM)
    done(claims.step("decide", claim, claims.operations))
    assert claims.read(claim)["status"] == "half_decided"
    assert claims.payable(claim) is None
    assert refusal(claims.step("decide", claim, claims.operations)) == (
        403,
        "second_person_needed",
    )
    assert trip.road.status(parcel) == "AT_HUB"
    done(claims.step("decide", claim, claims.finance))
    assert claims.payable(claim).left[Part.GOODS] == Decimal(7000)
    seen = done(trip.seller.get("/own-claims"))["items"][0]
    assert "Film" not in str(seen)


def test_a_refusal_is_explained_and_others_look_again(trip, claims) -> None:
    parcel = trip.at_hub(trip.book())
    claim = done(claims.tell(parcel))
    claims.ready(claim)
    why = {"not_paid": "refused_goods", "reason": "It held a lithium battery"}
    assert refusal(claims.prepare(claim, **why)) == (422, "evidence_needed")
    done(claims.prepare(claim, evidence="Photo 12", **why))
    done(claims.step("decide", claim, claims.finance))
    assert trip.road.status(parcel) == "AT_HUB"
    seen = done(trip.seller.get("/own-claims"))["items"][0]
    assert (seen["not_paid"], seen["reason"]) == ("refused_goods", "It held a lithium battery")
    assert (seen["can_object"], Decimal(seen["goods"])) == (True, Decimal(0))
    path = f"/own-claims/{claim['id']}/objection"
    done(trip.seller.send("POST", path, {"note": "It was a toy without one"}))
    assert trip.seller.send("POST", path, {"note": "Again"}).status_code == 409
    assert refusal(claims.prepare(claim)) == (403, "third_person_needed")
    done(claims.prepare(claim, claims.other_support))
    assert refusal(claims.step("decide", claim, claims.finance)) == (403, "third_person_needed")
    done(claims.step("decide", claim, claims.other_finance))
    assert refusal(claims.pay(claim, person=claims.finance)) == (403, "other_person_pays")
    done(claims.pay(claim))


def test_a_parcel_nobody_heard_of_has_a_claim_by_itself(trip, claims) -> None:
    job = "claims.look_for_missing"
    lost, waiting = trip.at_hub(trip.book()), trip.at_point(trip.book())
    held = trip.at_hub(trip.book())
    body = {"scope": "parcel", "subject_id": held, "grounds": "drugs", "note": "A smell"}
    done(claims.support.send("POST", "/holds", body))
    claims.after(hours=71)
    assert claims.run(job) == 0
    claims.after(hours=1)
    assert claims.run(job) == 1
    assert claims.run(job) == 0
    [claim] = done(claims.support.get("/claims"))["items"]
    assert (claim["parcel_id"], claim["told_by"]) == (lost, "system")
    assert claims.read(claim)["counts_as_lost"] is False
    claims.after(days=20)
    assert claims.read(claim)["counts_as_lost"] is True

    trip.rider.take(lost, trip.hub_desk.holder)
    trip.rider.sync()
    assert claims.run(job) == 1
    assert claims.read(claim)["status"] == "closed"
    assert done(claims.told_us(lost, kind="damaged"))["status"] == "open"
    assert waiting not in str(done(claims.support.get("/claims")))


def test_one_robbery_is_one_incident_with_a_claim_each(trip, claims) -> None:
    parcels = [trip.at_hub(trip.book()) for _ in range(2)]
    own = done(claims.tell(parcels[0]))
    body = {"parcel_ids": [*parcels, parcels[0]], "kind": "lost", "note": "Two men on a bike"}
    told = done(claims.support.send("POST", "/claims/incident", body))
    assert told["claims"] == 2
    path = f"/claims?incident_id={told['incident_id']}"
    found = done(claims.support.get(path))["items"]
    assert {one["parcel_id"] for one in found} == set(parcels)
    assert own["id"] in {one["id"] for one in found}
    ghost = {**body, "parcel_ids": [trip.book()]}
    assert refusal(claims.support.send("POST", "/claims/incident", ghost)) == (
        409,
        "parcel_not_with_us",
    )


def test_many_claims_are_a_sign_and_no_refusal(trip, claims) -> None:
    for _ in range(2):
        done(claims.told_us(trip.at_hub(trip.book()), "seller"))
    claim = done(claims.tell(trip.at_hub(trip.book())))
    seen = claims.read(claim)
    assert (seen["earlier_of_seller"], seen["earlier_of_recipient"]) == (2, 2)
    assert "earlier" not in str(done(trip.seller.get("/own-claims")))


def test_an_unpaid_claim_raises_an_alarm_long_before_the_wall(trip, claims) -> None:
    claim = done(claims.tell(trip.at_hub(trip.book())))
    assert claims.run("claims.chase") == 0
    claims.after(days=60)
    assert claims.run("claims.chase") == 1
    assert claims.finance.phone in claims.told(Notice.CLAIMS_WAIT)
    assert claims.run("claims.chase") == 0
    [overdue] = done(claims.support.get("/claims?overdue=true"))["items"]
    assert overdue["id"] == claim["id"]
    assert moment(overdue["wall_at"]) - moment(overdue["told_at"]) == timedelta(days=90)


def test_strangers_and_those_with_a_part_stay_out(trip, claims) -> None:
    number = {"number": claims.support.phone, "confirmation": claims.support.phone}
    own = trip.at_hub(trip.book(recipient={"name": "Me Myself", "phone": number}))
    assert refusal(claims.told_us(own)) == (403, "own_parcel")
    claim = done(claims.told_us(own, person=claims.other_support))
    assert refusal(claims.step("papers", claim, claims.support)) == (403, "own_parcel")

    stranger = trip.market.seller("Other Shop")
    assert claims.tell(own, person=stranger).status_code == 404
    path = f"/own-claims/{claim['id']}/objection"
    assert stranger.send("POST", path, {"note": "Mine"}).status_code == 404
    assert done(stranger.get("/own-claims"))["items"] == []
    for person in (trip.seller, stranger, trip.rider.person):
        assert person.get(f"/claims/{claim['id']}").status_code == 403
    assert refusal(claims.tell(trip.book())) == (409, "parcel_never_with_us")
    assert claims.tell(str(uuid4())).status_code == 404


def test_the_provider_says_twice_that_it_paid(trip, claims) -> None:
    claim = done(claims.tell(trip.at_hub(trip.book())))
    claims.approved(claim)
    for _ in range(2):
        claims.confirmed(claim, Part.GOODS, "RKT4M")
    seen = claims.read(claim)
    assert (len(seen["paid"]), seen["look_because"]) == (1, None)
    assert claims.payable(claim).left.keys() == {Part.PRICE}


def test_a_parcel_the_buyer_has_was_not_with_us_any_more(trip, claims) -> None:
    """A parcel that two people wrote down as delivered can still be claimed as never received."""
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    claim = done(claims.told_us(parcel))
    assert claims.read(claim)["answers"]["kind"] == "LOCATION"
    assert HolderRef(kind="RECIPIENT", id=parcel).id == parcel


def test_what_a_person_told_us_does_not_end_because_the_parcel_moved(trip, claims) -> None:
    parcel = trip.at_hub(trip.book())
    claims.after(hours=72)
    assert claims.run("claims.look_for_missing") == 1
    claim = done(claims.tell(parcel, "damaged"))
    seen = claims.read(claim)
    assert (seen["told_by"], seen["kind"]) == ("seller", "damaged")
    trip.clock.advance(timedelta(hours=1))
    trip.rider.take(parcel, trip.hub_desk.holder)
    trip.rider.sync()
    assert claims.run("claims.look_for_missing") == 0
    assert claims.read(claim)["status"] == "open"


def test_a_lost_parcel_that_turns_up_is_not_paid_before_somebody_looked(trip, claims, desk) -> None:
    job = "claims.look_for_missing"
    parcel = trip.at_hub(trip.book())
    claim = done(claims.tell(parcel))
    claims.approved(claim)
    trip.clock.advance(timedelta(minutes=5))
    trip.rider.take(parcel, trip.hub_desk.holder)
    assert trip.rider.sync()[-1] == ("CONFLICT", "AFTER_TERMINAL")
    for _ in range(2):
        assert claims.payable(claim) is None
        assert refusal(claims.pay(claim)) == (409, "claim_in_doubt")
    claims.told(Notice.CLAIMS_WAIT)
    assert claims.run(job) == 1
    assert claims.run(job) == 0
    assert claims.finance.phone in claims.told(Notice.CLAIMS_WAIT)
    assert claims.read(claim)["look_because"] == "found_after_decision"

    done(claims.step("looked", claim, claims.other_finance))
    assert claims.run(job) == 0
    assert claims.payable(claim) is None
    done(desk.resolve(claims.support, desk.found(parcel, "after_terminal"), "rejected"))
    assert claims.payable(claim).left.keys() == {Part.GOODS, Part.PRICE}


def test_a_record_after_a_delivery_does_not_stop_a_claim(trip, claims) -> None:
    parcel = trip.at_point(trip.book())
    trip.shop.enter(parcel, trip.road.code(parcel, "handover"))
    trip.shop.sync()
    claim = done(claims.tell(parcel, "damaged"))
    claims.approved(claim)
    trip.clock.advance(timedelta(minutes=5))
    trip.rider.take(parcel, trip.shop.holder)
    assert trip.rider.sync()[-1] == ("CONFLICT", "AFTER_TERMINAL")
    assert claims.run("claims.look_for_missing") == 0
    assert claims.payable(claim) is not None


def test_an_incident_has_no_parcel_of_who_writes_it_down(trip, claims) -> None:
    number = {"number": claims.support.phone, "confirmation": claims.support.phone}
    own = trip.at_hub(trip.book(recipient={"name": "Me Myself", "phone": number}))
    other = trip.at_hub(trip.book())
    body = {"parcel_ids": [other, own], "kind": "lost", "note": "Two men on a bike"}
    for _ in range(2):
        told = claims.support.send("POST", "/claims/incident", body)
        assert refusal(told) == (403, "own_parcel")
    assert done(claims.other_support.get("/claims"))["items"] == []


def test_all_at_once_is_one_claim_one_decision_and_one_payment(trip, claims, query) -> None:
    parcel = trip.at_hub(trip.book())
    told = at_once(
        lambda: claims.tell(parcel),
        lambda: claims.told_us(parcel),
        lambda: claims.told_us(parcel, person=claims.other_support),
    )
    [claim] = {done(one)["id"]: done(one) for one in told}.values()
    assert query("SELECT count(*) FROM claim_note") == [(3,)]
    claims.ready(claim)
    done(claims.prepare(claim))
    version = claims.read(claim)["version"]

    def decided(person):
        body = {"version": version, "note": "Looked at the papers"}
        return lambda: person.send("POST", f"/claims/{claim['id']}/decide", body)

    answers = at_once(decided(claims.finance), decided(claims.other_finance))
    assert sorted(one.status_code for one in answers) == [200, 409]

    version = claims.read(claim)["version"]

    def paid(reference):
        body = {
            "version": version,
            "part": "goods",
            "reference": reference,
            "paid_at": trip.clock.now().isoformat(),
        }
        return lambda: claims.payer.send("POST", f"/claims/{claim['id']}/paid", body)

    answers = at_once(paid("SGH7X2K9QP"), paid("SGH7X2K9QR"))
    assert sorted(one.status_code for one in answers) == [200, 409]
    assert query("SELECT count(*) FROM claim_payment") == [(1,)]


def test_who_tells_waits_for_who_decides_and_holds_nothing_they_need(trip, claims, query) -> None:
    parcel = trip.at_hub(trip.book())
    claim = done(claims.tell(parcel))
    kernel = trip.market.service.kernel
    waits = "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock'"
    with ThreadPoolExecutor(1) as pool:
        with kernel.transactions.begin(job_context(kernel.clock)) as uow:
            assert SqlClaims(uow.session).lock(UUID(claim["id"]))
            telling = pool.submit(claims.told_us, parcel)
            while query(waits) == [(0,)]:
                sleep(0.05)
            free = text("SELECT id FROM parcel WHERE id = :id FOR UPDATE NOWAIT")
            assert uow.session.execute(free, {"id": parcel}).one()
        assert telling.result().is_success
