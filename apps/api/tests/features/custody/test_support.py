"""What people decide about the log, and what the jobs tell them about."""

from datetime import timedelta
from uuid import UUID, uuid4

import pytest

from app.features.parcels.domain.record import Acceptance
from app.features.parcels.domain.values import Destination
from device_sim.payloads import HolderRef
from easylocker_rules import Grant


def refusal(response):
    return response.status_code, response.json()["error"]["code"]


@pytest.fixture
def support(world):
    return world.caller("support")


@pytest.fixture
def refused(crew):
    """A parcel, and an event that a revoked phone signed about it."""
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.world.set_status(UUID(phone.id), "REVOKED")
    crew.send(phone, crew.move(phone, parcel, phone, desk))
    (found,) = crew.exceptions()
    return phone, desk, parcel, found


def decide(person, found, ruling, version=1):
    body = {"version": version, "ruling": ruling, "resolution": "Asked both sides"}
    return person.send("POST", f"/custody-exceptions/{found['id']}/resolve", body)


def test_resolution_writes_corrective(crew, support, refused):
    phone, desk, parcel, found = refused
    response = decide(support, found, "accepted")
    assert response.status_code == 200, response.text
    answer = response.json()
    assert (answer["status"], answer["resolved_by"]) == ("resolved", support.user_id)
    assert answer["events"][0]["state"] == "resolved"
    assert crew.chain(parcel) == [("CORRECTIVE", phone.holder.id, desk.holder.id)]
    (link,) = crew.world.rows("SELECT * FROM custody_event")
    assert (link["corrects"], link["device_event_id"]) == (found["device_event_ids"], None)
    assert str(link["resolver_user_id"]) == support.user_id
    assert crew.world.holder_of(parcel)[2] == desk.holder.id
    recorded = crew.world.rows(
        "SELECT action, actor_id FROM audit_entry WHERE action LIKE 'cust%%'"
    )
    assert [(row["action"], str(row["actor_id"])) for row in recorded] == [
        ("custody_exception.resolved", support.user_id)
    ]
    assert refusal(decide(support, found, "rejected", 2)) == (409, "exception_resolved")


def test_a_rejected_event_leaves_the_parcel_and_is_still_on_the_chain(crew, support, refused):
    phone, _, parcel, found = refused
    assert decide(support, found, "rejected").status_code == 200
    assert crew.chain(parcel) == [("CORRECTIVE", phone.holder.id, phone.holder.id)]
    assert crew.world.holder_of(parcel)[2] == phone.holder.id


def test_an_accepted_event_releases_the_ones_that_waited_for_it(crew, support, refused):
    _, desk, parcel, found = refused
    second = crew.phone()
    assert crew.outcomes(crew.send(second, crew.move(second, parcel, desk, second))) == [
        ("PENDING", "WAITING_FOR_HOLDER")
    ]
    assert decide(support, found, "accepted").status_code == 200
    assert crew.world.holder_of(parcel)[2] == second.holder.id


def test_an_event_from_a_holder_who_gave_the_parcel_away_cannot_be_accepted(crew, support):
    phone, other, desk = crew.phone(), crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.send(other, crew.move(other, parcel, phone, desk))
    (found,) = crew.exceptions(kind="wrong_device")
    crew.send(phone, crew.move(phone, parcel, phone, crew.desk()))
    assert refusal(decide(support, found, "accepted")) == (409, "holder_moved_on")
    assert len(crew.chain(parcel)) == 1


def test_a_quarantined_event_is_never_applied(crew, support):
    phone = crew.phone()
    crew.send(phone, crew.beat(phone, battery_pct=400))
    (found,) = crew.exceptions(kind="quarantined")
    assert refusal(decide(support, found, "accepted")) == (422, "ruling_does_not_fit")
    assert decide(support, found, "noted").status_code == 200
    assert crew.exceptions()[0]["status"] == "resolved"


def test_nobody_decides_about_the_device_they_use(crew, refused):
    phone, _, parcel, found = refused
    rider = crew.world.caller("support", person=UUID(phone.holder.id))
    assert refusal(decide(rider, found, "accepted")) == (403, "own_device")
    assert crew.world.holder_of(parcel)[2] == phone.holder.id


def test_steps_and_versions(support, refused):
    found = refused[3]
    path = f"/custody-exceptions/{found['id']}"
    review = support.send("POST", f"{path}/review", {"version": 1}).json()
    assert (review["status"], review["reviewer_id"]) == ("in_review", support.user_id)
    assert decide(support, found, "rejected", 1).status_code == 409
    assert support.send("POST", f"{path}/escalate", {"version": 2}).json()["version"] == 3
    assert support.get("/custody-exceptions", params={"status": "escalated"}).json()["items"]
    assert not support.get("/custody-exceptions", params={"status": "open"}).json()["items"]
    assert support.get(f"/custody-exceptions/{uuid4()}").status_code == 404


@pytest.mark.parametrize("role", ["rider", "carrier_dispatcher", "point_staff", "seller_admin"])
def test_only_staff_see_and_decide_exceptions(crew, refused, role):
    person = crew.world.caller(role, uuid4())
    found = refused[3]
    assert person.get("/custody-exceptions").status_code == 403
    assert person.get(f"/custody-exceptions/{found['id']}").status_code == 403
    assert decide(person, found, "accepted").status_code == 403


class TestGaps:
    def path(self, phone):
        return f"/devices/{phone.id}/close-gap"

    def body(self, first=2, last=2):
        return {"first_missing": first, "last_missing": last, "reason": "The phone was repaired"}

    @pytest.fixture
    def gap(self, crew):
        phone, desk = crew.phone(), crew.desk()
        parcels = [crew.parcel(phone.holder) for _ in range(3)]
        events = [crew.move(phone, parcel, phone, desk) for parcel in parcels]
        crew.send(phone, events[0], events[2])
        return phone, desk, parcels, events

    def test_support_hears_of_it_once_and_closes_it(self, crew, support, gap):
        phone, desk, parcels, events = gap
        assert crew.world.run_job("alert_gaps") == 0
        assert refusal(support.send("POST", self.path(phone), self.body())) == (
            409,
            "gap_too_young",
        )
        crew.world.clock.advance(timedelta(hours=25))
        assert (crew.world.run_job("alert_gaps"), crew.world.run_job("alert_gaps")) == (1, 0)
        (alert,) = crew.exceptions(kind="sequence_gap")
        assert (alert["first_missing"], alert["last_missing"]) == (2, 2)
        assert refusal(decide(support, alert, "noted")) == (409, "close_the_gap")
        assert support.send("POST", self.path(phone), self.body()).status_code == 200
        assert crew.exceptions(kind="sequence_gap")[0]["status"] == "resolved"
        assert crew.world.run_job("judge_waiting") == 1
        assert crew.world.holder_of(parcels[2])[2] == desk.holder.id
        late = crew.send(phone, events[1])
        assert crew.outcomes(late) == [("QUARANTINED", "GAP_CLOSED")]
        assert (late["acknowledged_through"], late["conflict_at"]) == (3, None)
        assert crew.world.holder_of(parcels[1])[2] == phone.holder.id

    def test_the_numbers_must_be_the_ones_that_are_missing(self, crew, support, gap):
        phone = gap[0]
        crew.world.clock.advance(timedelta(hours=25))
        for wrong in ((1, 2), (2, 3), (3, 3)):
            response = support.send("POST", self.path(phone), self.body(*wrong))
            assert refusal(response) == (409, "gap_changed")
        crew.send(phone, gap[3][1])
        response = support.send("POST", self.path(phone), self.body())
        assert refusal(response) == (409, "no_gap")

    def test_a_dispatcher_cannot_close_one(self, crew, gap):
        dispatcher = crew.world.caller("carrier_dispatcher", uuid4())
        assert dispatcher.send("POST", self.path(gap[0]), self.body()).status_code == 403


def test_an_unconfirmed_handover_is_raised_once(crew):
    phone, desk = crew.phone(), crew.desk()
    lonely, pair = [crew.parcel(phone.holder) for _ in range(2)]
    crew.send(phone, crew.move(phone, lonely, phone, desk))
    handover = str(uuid4())
    crew.send(phone, crew.move(phone, pair, phone, desk, handover_id=handover))
    other = crew.move(desk, pair, phone, desk, handover_id=handover)
    assert crew.outcomes(crew.send(desk, other))[0][0] == "DUPLICATE"
    crew.world.clock.advance(timedelta(days=3))
    assert crew.world.run_job("alert_unconfirmed") == 1
    crew.world.run_job("alert_unconfirmed")
    (alert,) = crew.exceptions(kind="unconfirmed")
    assert str(alert["parcel_id"]) == lonely


def test_a_spent_code_does_not_open_a_second_handover(crew):
    first, second, giver = crew.phone(), crew.phone(), crew.phone()
    parcel = crew.parcel(giver.holder)
    now = crew.now_ms()
    code = Grant(str(uuid4()), parcel, None, "TRANSFER", now, now + 3_600_000, 3_600_000)
    crew.world.partners.grants.issue(code)
    taken = crew.move(first, parcel, giver, first, grant_id=code.id)
    assert crew.outcomes(crew.send(first, taken)) == [("APPLIED", None)]
    assert crew.world.partners.grants.known[code.id].consumed
    crew.send(first, crew.move(first, parcel, first, giver))
    again = crew.send(second, crew.move(second, parcel, giver, second, grant_id=code.id))
    assert crew.outcomes(again) == [("CONFLICT", "GRANT_REUSED")]


def test_a_grant_is_not_spent_when_the_parcel_refuses(crew, monkeypatch):
    first, giver = crew.phone(), crew.phone()
    parcel = crew.parcel(giver.holder)
    now = crew.now_ms()
    code = Grant(str(uuid4()), parcel, None, "TRANSFER", now, now + 3_600_000, 3_600_000)
    grants = crew.world.partners.grants
    grants.issue(code)
    monkeypatch.setattr(type(grants), "consume", _fails)
    event = crew.move(first, parcel, giver, first, grant_id=code.id)
    response = crew.world.post(first.id, crew.batch(first, event))
    assert response.status_code == 500
    assert crew.world.holder_of(parcel)[2] == giver.holder.id
    assert crew.chain(parcel) == []


def _fails(*_):
    raise RuntimeError("the grant store broke")


def test_a_first_parcel_taken_past_its_staffed_point_waits_for_a_person(crew, support):
    rider, chosen = crew.phone(), crew.desk()
    seller, end = str(uuid4()), crew.place()
    parcel = crew.world.parcel(
        "READY",
        HolderRef(kind="SELLER", id=seller).to_rule(),
        destination=Destination("POINT", location_id=end.id),
        acceptance=Acceptance("Kilimani", chosen.holder.id, contents_check_required=True),
    )

    def collect(unit):
        now = crew.now_ms()
        code = Grant(str(uuid4()), parcel, None, "COLLECT", now, now + 3_600_000, 3_600_000)
        crew.world.partners.grants.issue(code)
        giver = HolderRef(kind="SELLER", id=seller)
        event = crew.move(unit, parcel, giver, unit, kind="COLLECT", grant_id=code.id)
        return crew.outcomes(crew.send(unit, event))

    assert collect(rider) == [("CONFLICT", "WRONG_STATE")]
    (found,) = crew.exceptions()
    assert found["detail"] == "ContentsNotSeen"
    assert crew.world.holder_of(parcel)[:2] == ("READY", "SELLER")

    assert decide(support, found, "accepted").status_code == 200
    assert crew.world.holder_of(parcel) == ("IN_TRANSIT", "RIDER", rider.holder.id)


def test_a_wrong_code_on_a_phone_counts_and_any_other_refusal_does_not(crew):
    phone, grant = crew.phone(), str(uuid4())
    refused = [("WRONG_CODE", grant), ("LOCKED", grant), ("EXPIRED", grant), ("WRONG_CODE", None)]
    for reason, named in refused:
        phone.device.record_unchecked("CODE_REJECTED", {"reason": reason, "grant_id": named})
    events = phone.device.log.events
    crew.send(phone, *events)
    crew.send(phone, *events)

    counted = crew.world.partners.grants.wrong_codes
    assert counted == [(UUID(grant), UUID(phone.id), events[0].sequence)]


def test_a_revoked_phone_loses_every_code_it_was_sent(crew):
    phone, other = crew.phone(), crew.phone()
    now, grants = crew.now_ms(), crew.world.partners.grants
    codes = [
        Grant(str(uuid4()), str(uuid4()), None, "HANDOVER", now, now + 1000, 1000) for _ in range(2)
    ]
    for code, unit in zip(codes, (phone, other), strict=True):
        grants.issue(code, UUID(unit.id))
    boss = crew.world.caller("operations")
    lost = {"version": 1, "reason": "REPORTED_LOST", "after_sequence": None}
    assert boss.send("POST", f"/devices/{phone.id}/revoke", lost).status_code == 200

    crew.world.deliver()

    assert [grants.known[code.id].revoked for code in codes] == [True, False]
