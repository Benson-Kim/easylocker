from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

PRIVATE = ("712345678", "Achieng", "achieng@example.org", "Moi Avenue", "Blue gate", "Leather")


@pytest.fixture
def signed_in(api, sign_in) -> Any:
    """Starts the application inside the test, so that its log goes where the test reads it."""

    @contextmanager
    def start() -> Iterator[Any]:
        with TestClient(api) as client:
            yield sign_in(client)

    return start


def test_no_personal_data_in_logs_audit_outbox_or_stored_answers(capsys, signed_in, query) -> None:
    with signed_in() as seller:
        address = seller.address()
        recipient = seller.recipient(email="achieng@example.org", address_id=address["id"])
        parcel, key = seller.book(), uuid4().hex
        path = f"/recipients/{recipient['id']}"
        seller.send("PATCH", path, {"version": 1, "name": "Achieng O."})
        seller.send("PATCH", path, {"version": 1, "name": "Achieng P."})
        body = seller.booking()
        body["recipient"]["phone"]["confirmation"] = "0712345679"
        assert seller.send("POST", "/parcels", body).status_code == 422
        seller.fakes.standings.flagged.add("+254712345678")
        refused = seller.booking(pay_on_delivery="10")
        assert seller.send("POST", "/parcels", refused).status_code == 409
        for search in ("0712345678", "Achieng"):
            assert seller.get("/parcels", params={"search": search}).status_code == 200
        seller.send(
            "POST",
            f"/parcels/{parcel['id']}/cancel",
            {"version": 1, "reason": "OTHER", "note": "Achieng at Moi Avenue"},
            key=key,
        )
        kept = {
            "logs": capsys.readouterr().out,
            "audit": str(query("SELECT snapshot FROM audit_entry")),
            "outbox": str(query("SELECT payload FROM outbox")),
            "history": str(query("SELECT data FROM parcel_event")),
            "answers": str(query("SELECT key, scope, response FROM idempotency_record")),
        }

        assert "request.finished" in kept["logs"]
        leaks = [(place, word) for place, text in kept.items() for word in PRIVATE if word in text]
        assert leaks == []


def test_a_crash_while_booking_logs_no_personal_data(capsys, signed_in, monkeypatch) -> None:
    with signed_in() as seller:

        def broken(*_: object) -> bool:
            raise RuntimeError("the capacity service broke")

        monkeypatch.setattr(seller.fakes.capacity, "reserve", broken)
        response = seller.send("POST", "/parcels", seller.booking())
        logged = capsys.readouterr().out

        assert response.status_code == 500
        assert "request.crashed" in logged
        assert [word for word in PRIVATE if word in logged or word in response.text] == []


def test_a_database_refusal_logs_no_personal_data(capsys, signed_in, database) -> None:
    with signed_in() as seller:
        with database.cluster.connect_admin(database.name) as connection:
            connection.execute("ALTER TABLE parcel ADD CONSTRAINT nothing CHECK (weight_g < 0)")
        try:
            response = seller.send("POST", "/parcels", seller.booking())
        finally:
            with database.cluster.connect_admin(database.name) as connection:
                connection.execute("ALTER TABLE parcel DROP CONSTRAINT nothing")
        logged = capsys.readouterr().out

        assert response.status_code == 500
        assert "request.crashed" in logged
        assert [word for word in PRIVATE if word in logged or word in response.text] == []
