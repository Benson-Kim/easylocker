from uuid import UUID, uuid4

import pytest
from devdb.clock import FrozenClock
from devdb.partners import stand_ins
from devdb.telling import NobodyIsTold
from sqlalchemy import select

from app.features.parcels.consumers import parcel_consumers
from app.features.parcels.fakes import LOCKER, POINT, FakePartners
from app.shared.consumers import Message, PermanentFailure, Work
from app.shared.outbox import OutboxRow
from app.shared.ports import Subject
from app.shared.request_context import Actor, RequestContext

CANCEL = {"version": 1, "reason": "SOLD_ELSEWHERE"}


def test_cancelling_before_collection(seller, rows, query) -> None:
    parcel = seller.book()
    response = seller.send(
        "POST", f"/parcels/{parcel['id']}/cancel", {**CANCEL, "note": "Sold to a friend"}
    )

    assert response.status_code == 200
    answer = response.json()
    assert (answer["status"], answer["version"], answer["can_cancel"]) == ("CANCELLED", 2, False)
    shown = seller.get(f"/parcels/{parcel['id']}").json()
    assert (shown["cancel_reason"], shown["cancel_note"]) == ("SOLD_ELSEWHERE", "Sold to a friend")
    assert query("SELECT topic, consumer, subject_id::text FROM outbox ORDER BY topic") == [
        ("parcel.cancelled", "parcels.release_space", parcel["id"]),
        ("parcel.changed", "tests.follow_parcel", parcel["id"]),
        ("parcel.changed", "tests.follow_parcel", parcel["id"]),
    ]
    assert query("SELECT type FROM parcel_event ORDER BY parcel_version, ordinal") == [
        ("ParcelBooked",),
        ("ParcelCancelled",),
        ("LegClosed",),
        ("LegClosed",),
    ]
    assert "Sold to a friend" not in str(query("SELECT snapshot FROM audit_entry"))


def test_a_repeated_cancel_answers_the_same_and_happens_once(seller, rows) -> None:
    parcel, key = seller.book(), uuid4().hex
    path = f"/parcels/{parcel['id']}/cancel"
    first = seller.send("POST", path, CANCEL, key=key)
    again = seller.send("POST", path, CANCEL, key=key)

    assert again.json() == first.json()
    assert (rows("outbox"), rows("parcel_event")) == (3, 4)


@pytest.mark.parametrize("status", ["IN_TRANSIT", "AT_HUB", "AT_POINT", "DELIVERED", "CANCELLED"])
def test_a_collected_or_ended_parcel_cannot_be_cancelled(seller, real, store, rows, status) -> None:
    record = store(real(status, seller.organisation_id))
    response = seller.send("POST", f"/parcels/{record.id}/cancel", CANCEL)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "not_possible_in_this_state"
    assert response.json()["error"]["details"] == {"status": status}
    assert rows("outbox") == 0
    assert seller.get(f"/parcels/{record.id}").json()["can_cancel"] is False


@pytest.mark.parametrize("action", ["cancel", "return"])
def test_stale_write_409(seller, action) -> None:
    parcel = seller.book()
    path = f"/parcels/{parcel['id']}"
    colleague = seller.colleague("seller_staff")
    colleague.send("POST", f"{path}/cancel", CANCEL)
    stale = {**CANCEL} if action == "cancel" else {"version": 1}
    response = seller.send("POST", f"{path}/{action}", stale)

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "stale_version"
    assert error["clash"]["version"] == 2
    assert error["clash"]["values"]["status"] == "CANCELLED"
    assert error["clash"]["saved_by"]["role"] == "seller_staff"


@pytest.mark.parametrize("extra", ["status", "holder", "seller_organisation_id", "refund"])
@pytest.mark.parametrize("action", ["cancel", "return"])
def test_a_change_takes_no_other_fields(seller, action, extra) -> None:
    path = f"/parcels/{seller.book()['id']}/{action}"
    body = CANCEL if action == "cancel" else {"version": 1}

    assert seller.send("POST", path, {**body, extra: "x"}).status_code == 422


def test_a_client_cannot_name_the_reason_of_a_return(seller) -> None:
    path = f"/parcels/{seller.book()['id']}/return"

    assert seller.send("POST", path, {"version": 1, "reason": "UNCLAIMED"}).status_code == 422


@pytest.mark.parametrize(
    ("status", "changes", "reason"),
    [
        ("AT_HUB", {"failed_attempts": 3}, "ATTEMPTS_EXHAUSTED"),
        ("EXPIRED", {}, "UNCLAIMED"),
        ("IN_CUSTODY", {}, "RECLAIMED_BY_SELLER"),
    ],
)
def test_a_return_with_grounds_is_planned(
    seller, real, store, query, status, changes, reason
) -> None:
    route = "assigned" if status == "AT_HUB" else "outbound"
    record = store(real(status, seller.organisation_id, route=route, **changes))
    path = f"/parcels/{record.id}"
    assert seller.get(path).json()["can_request_return"] is True
    response = seller.send("POST", f"{path}/return", {"version": record.version})

    assert response.status_code == 200, response.text
    assert response.json()["can_request_return"] is False
    events = query("SELECT data FROM parcel_event WHERE data ? 'reason'")
    assert reason in [data["reason"] for (data,) in events]
    assert query("SELECT count(*) FROM parcel_leg WHERE kind = 'RETURN'") == [(1,)]
    again = seller.send("POST", f"{path}/return", {"version": response.json()["version"]})
    assert again.json()["error"]["code"] == "return_already_planned"


@pytest.mark.parametrize("status", ["BOOKED", "AT_HUB", "IN_TRANSIT", "DELIVERED"])
def test_a_return_without_grounds_is_refused(seller, real, store, status) -> None:
    route = "assigned" if status == "AT_HUB" else "outbound"
    record = store(real(status, seller.organisation_id, route=route))
    response = seller.send("POST", f"/parcels/{record.id}/return", {"version": record.version})

    assert (response.status_code, response.json()["error"]["code"]) == (409, "return_not_possible")


def test_a_closed_destination_is_ground_for_a_return(seller, real, store) -> None:
    record = store(real("AT_HUB", seller.organisation_id, route="assigned"))
    seller.fakes.locations.close(POINT, "CLOSED")

    assert seller.get(f"/parcels/{record.id}").json()["can_request_return"] is True


def delivered(api, clock, subject: Subject | None) -> tuple[Message, Work]:
    actor = Actor.system()
    message = Message(uuid4(), "parcel.cancelled", {"version": 2}, subject, actor, "request-1", 1)
    context = RequestContext(actor, "request-1", clock)
    return message, Work(api.state.kernel.transactions, context, clock.now())


def test_the_space_of_a_cancelled_parcel_is_given_back_once(client, api, clock) -> None:
    fakes, parcel_id = FakePartners(), uuid4()
    fakes.capacity.held = {str(parcel_id): LOCKER, "other": LOCKER}
    [consumer, _] = parcel_consumers(stand_ins(fakes), lambda uow: NobodyIsTold())
    for _ in range(2):
        consumer.handle(*delivered(api, clock, Subject("parcel", parcel_id)))

    assert fakes.capacity.held == {"other": LOCKER}
    with pytest.raises(PermanentFailure):
        consumer.handle(*delivered(api, clock, None))


def test_the_announcement_carries_ids_only(seller, api) -> None:
    parcel = seller.book()
    seller.send("POST", f"/parcels/{parcel['id']}/cancel", {**CANCEL, "note": "private"})
    with api.state.kernel.transactions.sessions() as session:
        rows = session.scalars(select(OutboxRow).order_by(OutboxRow.position)).all()

    assert [row.payload for row in rows] == [{"version": 1}, {"version": 2}, {"version": 2}]
    assert {row.subject_id for row in rows} == {UUID(parcel["id"])}


def test_the_clock_is_the_servers(seller, clock: FrozenClock) -> None:
    assert seller.book()["created_at"].startswith(clock.now().strftime("%Y-%m-%dT%H:%M"))
