"""What a phone hears later about records that the server already has."""

import json
from datetime import timedelta
from uuid import UUID, uuid4

import pytest

from app.features.custody.wiring import ASKS_PER_DEVICE
from app.features.devices.domain import Purpose, request_message

DAY_MS = 86_400_000


def signed(crew, unit, body, purpose=Purpose.OUTCOMES, by=None):
    sent = body if isinstance(body, bytes) else json.dumps(body).encode()
    signature = crew.world.signers[(by or unit).id](request_message(purpose, sent))
    headers = {"Content-Type": "application/json", "Device-Signature": signature}
    return crew.world.client.post("/device-outcomes", content=sent, headers=headers)


def asking(unit, since=None, after=0, log_of=None):
    log_of = log_of or unit.id
    return {"device_id": unit.id, "log_of": log_of, "changed_since_ms": since, "after": after}


def ask(crew, unit, since=None, after=0, log_of=None):
    body = asking(unit, since, after, log_of)
    response = signed(crew, unit, body)
    assert response.status_code == 200, response.text
    return response.json()


def told(answer):
    names = ("sequence", "outcome", "reason", "awaits_other_side", "with_you")
    return [tuple(one[name] for name in names) for one in answer["results"]]


def later(crew, **span):
    crew.world.clock.advance(timedelta(**span))


def accept(crew, ruling="accepted"):
    support = crew.world.caller("support")
    (found,) = [one for one in crew.exceptions() if one["status"] == "open"]
    body = {"version": found["version"], "ruling": ruling, "resolution": "Asked both sides"}
    response = support.send("POST", f"/custody-exceptions/{found['id']}/resolve", body)
    assert response.status_code == 200, response.text


def test_a_record_that_waited_is_told_when_it_is_settled(crew):
    giver, taker, desk = crew.phone(), crew.phone(), crew.desk()
    parcel = crew.parcel(giver.holder)
    crew.send(taker, crew.move(taker, parcel, desk, taker))
    before = ask(crew, taker)
    assert told(before) == [(1, "PENDING", "WAITING_FOR_HOLDER", False, None)]

    later(crew, minutes=20)
    crew.send(giver, crew.move(giver, parcel, giver, desk))

    after = ask(crew, taker, since=before["through_ms"])
    assert told(after) == [(1, "APPLIED", None, False, True)]
    assert after["results"][0]["corrected_at_ms"] is None


def test_a_release_is_told_when_the_other_side_confirms_it(crew):
    phone, desk = crew.phone(), crew.desk()
    parcel, handover = crew.parcel(phone.holder), str(uuid4())
    crew.send(phone, crew.move(phone, parcel, phone, desk, handover_id=handover))
    before = ask(crew, phone)
    assert told(before) == [(1, "APPLIED", None, True, False)]

    later(crew, hours=3)
    crew.send(desk, crew.move(desk, parcel, phone, desk, handover_id=handover))

    assert told(ask(crew, phone, since=before["through_ms"])) == [
        (1, "APPLIED", None, False, False)
    ]


def test_nothing_is_told_twice_once_the_overlap_is_over(crew):
    phone, desk = crew.phone(), crew.desk()
    crew.send(phone, crew.move(phone, crew.parcel(phone.holder), phone, desk))
    later(crew, minutes=10)
    first = ask(crew, phone)
    assert len(first["results"]) == 1

    later(crew, minutes=10)
    assert ask(crew, phone, since=first["through_ms"])["results"] == []


def test_a_confirmed_record_that_staff_corrected_later_is_told_again(crew):
    first, second, desk = crew.phone(), crew.phone(), crew.desk()
    parcel = crew.parcel(desk.holder)
    for _ in range(2):
        crew.send(second, crew.move(second, crew.parcel(desk.holder), desk, second))
    crew.send(first, crew.move(first, parcel, desk, first))
    before = ask(crew, first)
    assert told(before) == [(1, "APPLIED", None, False, True)]
    later(crew, days=9)
    crew.world.set_status(UUID(second.id), "REVOKED")
    crew.send(second, crew.move(second, parcel, first, second))
    accept(crew)

    after = ask(crew, first, since=before["through_ms"])

    assert told(after) == [(1, "APPLIED", None, False, False)]
    assert after["results"][0]["corrected_at_ms"] == crew.now_ms()


def test_what_a_correction_let_through_was_not_corrected_itself(crew):
    """Both have the same time, so the order of the chain has to say which came first."""
    first, second, third = crew.phone(), crew.phone(), crew.phone()
    parcel, desk = crew.parcel(first.holder), crew.desk()
    crew.world.set_status(UUID(first.id), "REVOKED")
    crew.send(first, crew.move(first, parcel, first, desk))
    crew.send(second, crew.move(second, parcel, desk, second))
    later(crew, hours=1)
    accept(crew)
    (result,) = ask(crew, second)["results"]
    assert (result["outcome"], result["corrected_at_ms"], result["with_you"]) == (
        "APPLIED",
        None,
        True,
    )
    assert ask(crew, third)["results"] == []


def test_a_holder_is_told_that_the_other_side_took_the_parcel(crew):
    """The rider who handed it in and forgot to say so is not left with it for ever."""
    phone, first, second = crew.phone(), crew.desk(), crew.desk()
    parcel = crew.parcel(first.holder)
    crew.send(phone, crew.move(phone, parcel, first, phone))
    before = ask(crew, phone)
    assert told(before) == [(1, "APPLIED", None, False, True)]
    later(crew, hours=2)
    crew.send(second, crew.move(second, parcel, phone, second))

    after = ask(crew, phone, since=before["through_ms"])

    assert told(after) == [(1, "APPLIED", None, False, False)]
    assert after["results"][0]["corrected_at_ms"] is None


def test_a_decision_that_moves_nothing_is_no_correction(crew):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.send(phone, crew.move(phone, parcel, desk, phone, grant_id=str(uuid4())))
    before = ask(crew, phone)
    assert before["results"][0]["outcome"] in ("CONFLICT", "QUARANTINED", "PENDING")
    crew.world.clock.advance(timedelta(days=4))
    crew.world.run_job("recheck_pending")
    accept(crew, "rejected")

    (result,) = ask(crew, phone, since=before["through_ms"])["results"]

    assert (result["outcome"], result["corrected_at_ms"]) == ("RESOLVED", None)
    assert result["with_you"] is True


def test_a_refused_record_that_staff_accepted_is_resolved(crew):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.world.set_status(UUID(phone.id), "REVOKED")
    crew.send(phone, crew.move(phone, parcel, phone, desk))
    before = ask(crew, phone)
    assert told(before) == [(1, "CONFLICT", "REVOKED_DEVICE", False, None)]
    later(crew, days=1)
    accept(crew)

    assert told(ask(crew, phone, since=before["through_ms"])) == [
        (1, "RESOLVED", "REVOKED_DEVICE", False, False)
    ]


def test_many_records_come_in_pages_and_none_is_left_out(crew):
    phone = crew.phone()
    for _ in range(3):
        crew.send(phone, *[crew.beat(phone) for _ in range(70)])
    seen, after, pages = [], 0, 0
    while after is not None:
        answer = ask(crew, phone, after=after)
        seen += [one["sequence"] for one in answer["results"]]
        after, pages = answer["next_after"], pages + 1
    assert (seen, pages) == (list(range(1, 211)), 3)


def test_a_phone_asks_only_from_the_oldest_record_it_still_keeps(crew):
    phone = crew.phone()
    crew.send(phone, *[crew.beat(phone) for _ in range(5)])
    assert [one["sequence"] for one in ask(crew, phone, after=3)["results"]] == [4, 5]


def test_without_a_time_the_last_thirty_days_are_told(crew):
    phone = crew.phone()
    crew.send(phone, crew.beat(phone))
    later(crew, days=31)
    crew.send(phone, crew.beat(phone))
    assert [one["sequence"] for one in ask(crew, phone)["results"]] == [2]
    old = crew.now_ms() - 40 * DAY_MS
    assert [one["sequence"] for one in ask(crew, phone, since=old)["results"]] == [1, 2]


def test_a_device_hears_of_its_own_records_only(crew):
    phone, other, desk = crew.phone(), crew.phone(), crew.desk()
    crew.send(phone, crew.move(phone, crew.parcel(phone.holder), phone, desk))
    assert ask(crew, other)["results"] == []


def test_only_the_device_itself_may_ask(crew):
    phone, other = crew.phone(), crew.phone()
    body = asking(phone)
    answers = [
        signed(crew, phone, body, by=other),
        signed(crew, phone, body, purpose=Purpose.SYNC),
        signed(crew, phone, {**body, "more": 1}),
        signed(crew, phone, {**body, "after": -1}),
        signed(crew, phone, {**body, "changed_since_ms": 2**60}),
        signed(crew, phone, b"["),
        crew.world.client.post("/device-outcomes", json=body),
    ]
    assert {answer.status_code for answer in answers} == {401}


@pytest.mark.parametrize("status", ["SUSPENDED", "REVOKED"])
def test_a_phone_on_hold_or_revoked_still_hears_what_became_of_its_records(crew, status):
    phone, desk = crew.phone(), crew.desk()
    crew.send(phone, crew.move(phone, crew.parcel(phone.holder), phone, desk))
    crew.world.set_status(UUID(phone.id), status)
    assert told(ask(crew, phone)) == [(1, "APPLIED", None, True, False)]


def replaces(crew, new, old, approved=True):
    with crew.world.kernel.engine.begin() as connection:
        connection.exec_driver_sql(
            "UPDATE device SET replaces_device_id = %s, approved_by = %s, status = %s"
            " WHERE id = %s",
            (
                UUID(old.id),
                crew.world.person() if approved else None,
                "active" if approved else "registered",
                UUID(new.id),
            ),
        )


def test_a_phone_asks_for_the_one_it_replaced_and_for_no_other(crew):
    """The key is lost and the person still answers for what they recorded with it."""
    old, middle, new, stranger = [crew.phone() for _ in range(4)]
    crew.send(old, crew.move(old, crew.parcel(old.holder), old, crew.desk()))
    replaces(crew, middle, old)
    replaces(crew, new, middle)

    answer = ask(crew, new, log_of=old.id)

    assert answer["log_of"] == old.id
    assert told(answer) == [(1, "APPLIED", None, True, False)]
    for unit, log in ((stranger, old), (old, new), (new, stranger)):
        refused = signed(crew, unit, asking(unit, log_of=log.id))
        assert (refused.status_code, refused.json()["error"]["code"]) == (404, "not_your_log")
    unknown = signed(crew, new, asking(new, log_of=str(uuid4())))
    assert unknown.status_code == 404


def test_a_phone_that_only_claims_to_replace_another_hears_nothing_of_it(crew):
    old, new = crew.phone(), crew.phone()
    replaces(crew, new, old, approved=False)
    assert signed(crew, new, asking(new, log_of=old.id)).status_code == 404


def test_a_broken_phone_is_stopped_and_the_others_are_not(crew):
    broken, other = crew.phone(), crew.phone()
    answers = []
    while len(answers) <= ASKS_PER_DEVICE.count and all(it.status_code == 200 for it in answers):
        answers.append(signed(crew, broken, asking(broken)))
    assert answers[-1].status_code == 429
    assert len(answers) > ASKS_PER_DEVICE.count // 2
    assert int(answers[-1].headers["retry-after"]) > 0
    ask(crew, other)


def test_the_answer_names_no_parcel_and_nobody(crew):
    phone, desk = crew.phone(), crew.desk()
    parcel = crew.parcel(phone.holder)
    crew.send(phone, crew.move(phone, parcel, phone, desk))
    said = json.dumps(ask(crew, phone))
    assert not any(it in said for it in (parcel, phone.holder.id, desk.holder.id, "Achieng"))
