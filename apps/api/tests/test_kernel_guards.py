from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.sample.adapters import SqlNotes
from devdb.sample.domain import Note
from devdb.sample.events import NOTE_WRITTEN
from devdb.sample.tables import NoteRow
from sqlalchemy import delete, select, text, update

from app.shared.errors import StaleVersion
from app.shared.outbox import UnroutableEvent
from app.shared.ports import AuditRecord, Subject, Topic
from app.shared.request_context import Actor, RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.sensitive import SensitiveValue
from app.shared.tenancy import UnscopedAccess
from app.shared.uow import NestedUnitOfWork


@pytest.fixture
def context(clock) -> RequestContext:
    return RequestContext(Actor.person(uuid4(), uuid4()), "request-1", clock)


@pytest.fixture
def begin(client, api, context):
    return lambda: api.state.kernel.transactions.begin(context)


SENSITIVE = [
    {"pickup_code": "XK39PQ7M"},
    {"recipient": {"phone": "0712345678"}},
    {"parcels": [{"handoverCode": "1234"}]},
    {"accesstoken": "abc"},
    {"value": Secret("abc")},
]


@pytest.mark.parametrize("snapshot", SENSITIVE)
def test_audit_snapshot_refuses_sensitive_keys(begin, rows, snapshot) -> None:
    with pytest.raises(SensitiveValue), begin() as uow:
        uow.audit.record(AuditRecord("parcel.booked", Subject("parcel", uuid4()), snapshot))
    assert rows("audit_entry") == 0


@pytest.mark.parametrize("payload", SENSITIVE)
def test_outbox_payload_refuses_sensitive_keys(begin, rows, payload) -> None:
    with pytest.raises(SensitiveValue), begin() as uow:
        uow.outbox.enqueue(NOTE_WRITTEN, payload, subject=Subject("note", uuid4()))
    assert rows("outbox") == 0


def test_the_guard_names_the_field_but_not_the_value(begin) -> None:
    with pytest.raises(SensitiveValue) as refused, begin() as uow:
        uow.outbox.enqueue(NOTE_WRITTEN, {"a": {"pickup_code": "XK39PQ7M"}})
    assert "a.pickup_code" in str(refused.value)
    assert "XK39PQ7M" not in str(refused.value)


def test_an_event_nobody_consumes_is_refused(begin, rows) -> None:
    with pytest.raises(UnroutableEvent, match=r"note\.writen"), begin() as uow:
        uow.outbox.enqueue(Topic("note.writen"), {})
    assert rows("outbox") == 0


def test_an_ordered_event_needs_a_subject(begin) -> None:
    with pytest.raises(UnroutableEvent, match="needs a subject"), begin() as uow:
        uow.outbox.enqueue(NOTE_WRITTEN, {})


def test_the_outbox_row_carries_actor_subject_and_request(begin, context, query) -> None:
    subject = Subject("note", uuid4())
    with begin() as uow:
        uow.outbox.enqueue(NOTE_WRITTEN, {"version": 1}, subject=subject)

    assert query(
        "SELECT actor_kind, actor_id, organisation_id, subject_kind, subject_id, request_id,"
        " consumer, lane FROM outbox"
    ) == [
        (
            "person",
            context.actor.id,
            context.actor.organisation_id,
            "note",
            subject.id,
            "request-1",
            "note.feed",
            "bulk",
        )
    ]


@pytest.mark.parametrize(
    "statement",
    [
        select(NoteRow),
        select(NoteRow.title),
        update(NoteRow).values(title="x"),
        delete(NoteRow),
    ],
)
def test_a_statement_without_a_scope_is_refused(begin, statement) -> None:
    with pytest.raises(UnscopedAccess, match="NoteRow"), begin() as uow:
        uow.session.execute(statement)


def test_loading_by_id_without_a_scope_is_refused(begin) -> None:
    with pytest.raises(UnscopedAccess), begin() as uow:
        uow.session.get(NoteRow, uuid4())


def test_a_versioned_update_stays_inside_its_scope(begin, context) -> None:
    mine = Scope.organisation(context.actor.organisation_id)
    note = Note.write(uuid4(), mine.organisation_id, "Title", "Body", context.now())
    with begin() as uow:
        SqlNotes(uow.session).add(note)

    with pytest.raises(StaleVersion), begin() as uow:
        SqlNotes(uow.session).save(Scope.organisation(uuid4()), note, 1)
    with begin() as uow:
        assert SqlNotes(uow.session).find(mine, note.id).version == 1
        assert SqlNotes(uow.session).find(Scope.all_organisations(), note.id) is not None


def test_times_come_back_in_utc_whatever_the_server_is_set_to(fresh_sample_database, clock) -> None:
    from devdb.callers import Caller, sample_app
    from fastapi.testclient import TestClient

    name = fresh_sample_database.name
    with fresh_sample_database.cluster.connect_admin(name) as connection:
        connection.execute(f"ALTER DATABASE {name} SET timezone = 'Africa/Nairobi'")

    with TestClient(sample_app(fresh_sample_database, clock)) as client:
        caller = Caller(client)
        written = caller.write_note()
        read = caller.get(f"/notes/{written['id']}").json()

    assert written["created_at"] == read["created_at"]
    assert read["created_at"].endswith("Z")


def test_request_and_organisation_lookups_are_indexed(query) -> None:
    indexes = {row[0] for row in query("SELECT indexname FROM pg_indexes")}

    assert {
        "ix_audit_entry_request_id",
        "ix_audit_entry_organisation_id_occurred_at",
        "ix_outbox_request_id",
    } <= indexes


def test_positions_follow_the_order_of_writing(begin, query) -> None:
    subject = Subject("note", uuid4())
    with begin() as uow:
        for number in range(30):
            uow.outbox.enqueue(NOTE_WRITTEN, {"n": number}, subject=subject)

    written = query("SELECT (payload->>'n')::int FROM outbox ORDER BY position")
    assert [row[0] for row in written] == list(range(30))


def test_a_later_event_ages_from_when_it_was_due(begin, context, query) -> None:
    later = context.now() + timedelta(hours=3)
    with begin() as uow:
        uow.outbox.enqueue(NOTE_WRITTEN, {}, subject=Subject("note", uuid4()), available_at=later)

    assert query("SELECT due_since = available_at FROM outbox") == [(True,)]


def test_the_application_session_runs_in_utc(begin) -> None:
    with begin() as uow:
        assert uow.session.scalar(text("SHOW timezone")) == "UTC"


def test_a_unit_of_work_cannot_be_opened_inside_another(begin, rows) -> None:
    subject = Subject("note", uuid4())

    def nest() -> None:
        with begin() as outer:
            outer.outbox.enqueue(NOTE_WRITTEN, {"n": 1}, subject=subject)
            with begin() as inner:
                inner.outbox.enqueue(NOTE_WRITTEN, {"n": 2}, subject=subject)

    with pytest.raises(NestedUnitOfWork):
        nest()
    assert rows("outbox") == 0
    with begin() as uow:
        uow.outbox.enqueue(NOTE_WRITTEN, {"n": 3}, subject=subject)
    assert rows("outbox") == 1
