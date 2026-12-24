from datetime import timedelta
from uuid import uuid4

import pytest
from devdb.callers import Caller


def test_write_read_and_audit(caller, rows, database) -> None:
    note = caller.write_note()

    assert caller.get(f"/notes/{note['id']}").json() == note
    assert (rows("note"), rows("audit_entry"), rows("outbox")) == (1, 1, 1)
    with database.cluster.connect_admin(database.name) as connection:
        audited = connection.execute(
            "SELECT action, subject_id::text, organisation_id::text, actor_kind, actor_id::text,"
            " schema_version, snapshot, length(request_id) > 0 FROM audit_entry"
        ).fetchone()
    assert audited == (
        "note.written",
        note["id"],
        caller.organisation_id,
        "person",
        caller.headers["X-Stub-User"],
        1,
        {"status": "active", "version": 1, "wrong_guesses": 0},
        True,
    )


def test_organisation_is_not_in_the_response(caller) -> None:
    assert "organisation_id" not in caller.write_note()


@pytest.mark.parametrize(
    ("method", "suffix", "body"),
    [
        ("GET", "", None),
        ("PUT", "", {"version": 1, "title": "Taken", "body": "over"}),
        ("PATCH", "", {"version": 1, "title": "Taken"}),
        ("POST", "/archive", {"version": 1}),
    ],
)
def test_other_organisation_is_refused_by_id(
    caller, outsider, rows, method: str, suffix: str, body
) -> None:
    note = caller.write_note()

    foreign = outsider.send(method, f"/notes/{note['id']}{suffix}", body)
    missing = outsider.send(method, f"/notes/{uuid4()}{suffix}", body)

    assert foreign.status_code == missing.status_code == 404
    assert foreign.json()["error"]["code"] == missing.json()["error"]["code"]
    assert foreign.json()["error"]["message"] == missing.json()["error"]["message"]
    assert caller.get(f"/notes/{note['id']}").json() == note
    assert rows("audit_entry") == 1


def test_list_shows_only_the_callers_organisation(caller, outsider) -> None:
    mine = caller.write_note()
    outsider.write_note()

    assert [item["id"] for item in caller.get("/notes").json()["items"]] == [mine["id"]]


def test_a_cursor_from_another_organisation_reveals_nothing(caller, outsider) -> None:
    for _ in range(3):
        caller.write_note()
    cursor = caller.get("/notes?limit=1").json()["next_cursor"]

    assert outsider.get("/notes", params={"cursor": cursor}).json()["items"] == []


def test_pages_cover_every_note_once_newest_first(caller, clock) -> None:
    written = []
    for index in range(7):
        written.append(caller.write_note(title=f"Note {index}")["id"])
        if index % 3 == 0:
            clock.advance(timedelta(seconds=1))

    seen, cursor = [], None
    while True:
        params = {"limit": 3, **({"cursor": cursor} if cursor else {})}
        page = caller.get("/notes", params=params).json()
        assert len(page["items"]) <= 3
        seen += page["items"]
        cursor = page["next_cursor"]
        if cursor is None:
            break

    assert len(seen) == 7
    assert {item["id"] for item in seen} == set(written)
    assert [item["created_at"] for item in seen] == sorted(
        (item["created_at"] for item in seen), reverse=True
    )


@pytest.mark.parametrize("limit", [0, -1, 101, "many"])
def test_page_size_is_bounded(caller, limit) -> None:
    assert caller.get("/notes", params={"limit": limit}).status_code == 422


@pytest.mark.parametrize(
    "cursor", ["%%%", "bm90anNvbg", "e30", "WzEsMl0", "' OR 1=1 --", "W251bGwsbnVsbF0", "é"]
)
def test_a_damaged_cursor_is_refused(caller, cursor: str) -> None:
    response = caller.get("/notes", params={"cursor": cursor})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_cursor"


def test_stale_write_409(caller) -> None:
    note = caller.write_note()
    path = f"/notes/{note['id']}"
    first = caller.send("PATCH", path, {"version": 1, "title": "First"})
    second = caller.send("PATCH", path, {"version": 1, "title": "Second"})

    assert first.status_code == 200
    assert first.json()["version"] == 2
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "stale_version"
    assert caller.get(path).json()["title"] == "First"


@pytest.mark.parametrize("missing", ["version", "title", "body"])
def test_put_rejects_missing_fields(caller, missing: str) -> None:
    note = caller.write_note()
    body = {"version": 1, "title": "New", "body": "New"}
    del body[missing]

    response = caller.send("PUT", f"/notes/{note['id']}", body)

    assert response.status_code == 422
    assert response.json()["error"]["fields"][0]["location"] == ["body", missing]
    assert caller.get(f"/notes/{note['id']}").json() == note


def test_patch_keeps_unspecified_fields(caller) -> None:
    note = caller.write_note(title="Old title", body="Old body")
    path = f"/notes/{note['id']}"

    titled = caller.send("PATCH", path, {"version": 1, "title": "New title"}).json()
    emptied = caller.send("PATCH", path, {"version": 2, "body": ""}).json()

    assert (titled["title"], titled["body"]) == ("New title", "Old body")
    assert (emptied["title"], emptied["body"]) == ("New title", "")


@pytest.mark.parametrize("body", [{"version": 1}, {"version": 1, "title": None}])
def test_patch_refuses_nothing_and_null(caller, body) -> None:
    note = caller.write_note()

    assert caller.send("PATCH", f"/notes/{note['id']}", body).status_code == 422


@pytest.mark.parametrize(
    "extra", ["id", "organisation_id", "status", "created_at", "updated_at", "is_admin"]
)
def test_fields_the_caller_may_not_set_are_refused(caller, extra: str) -> None:
    note = caller.write_note()
    body = {"version": 1, "title": "New", "body": "New", extra: "x"}

    assert caller.send("PUT", f"/notes/{note['id']}", body).status_code == 422
    assert caller.send("PATCH", f"/notes/{note['id']}", body).status_code == 422
    del body["version"]
    assert caller.send("POST", "/notes", body).status_code == 422


def test_an_archived_note_no_longer_changes(caller) -> None:
    path = f"/notes/{caller.write_note()['id']}"

    assert caller.send("POST", f"{path}/archive", {"version": 1}).json()["status"] == "archived"
    refused = caller.send("PATCH", path, {"version": 2, "title": "Late"})
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "note_archived")


@pytest.mark.parametrize(
    "text", ["'; DROP TABLE note; --", '" OR 1=1', "%_\\", "${7*7}", "{{7*7}}", "O'Kimani 😀"]
)
def test_hostile_text_is_stored_as_text(caller, text: str) -> None:
    note = caller.write_note(title=text, body=text)

    assert caller.get(f"/notes/{note['id']}").json()["title"] == text


def test_text_the_database_cannot_hold_is_a_validation_error(caller) -> None:
    response = caller.send("POST", "/notes", {"title": "nul \x00 byte", "body": ""})

    assert (response.status_code, response.json()["error"]["code"]) == (422, "validation_failed")


@pytest.mark.parametrize("path", ["/notes/1", "/notes/1%20OR%201=1", "/notes/'"])
def test_an_id_that_is_not_a_uuid_is_refused(caller, path: str) -> None:
    assert caller.get(path).status_code == 422


@pytest.mark.parametrize("version", ["1", True, 1.0, 1.5, None])
def test_version_must_be_an_integer(caller, version) -> None:
    note = caller.write_note()
    body = {"version": version, "title": "New"}

    assert caller.send("PATCH", f"/notes/{note['id']}", body).status_code == 422


def test_a_read_says_when_its_data_was_read(caller, clock) -> None:
    note = caller.write_note()
    clock.advance(timedelta(minutes=5))
    read_at = clock.now().isoformat().replace("+00:00", "Z")

    for path in (f"/notes/{note['id']}", "/notes"):
        assert caller.get(path).json()["as_of"] == read_at
    assert note["as_of"] != read_at


def test_a_stale_write_is_answered_with_the_record_as_it_is_now(caller, clock) -> None:
    path = f"/notes/{caller.write_note()['id']}"
    editor = Caller(caller.client, caller.organisation_id)
    editor.headers["X-Stub-Role"] = "seller_admin"
    clock.advance(timedelta(minutes=1))
    saved = editor.send("PATCH", path, {"version": 1, "title": "First"}).json()
    clock.advance(timedelta(minutes=1))

    refused = caller.send("PATCH", path, {"version": 1, "title": "Second"})

    error = refused.json()["error"]
    assert (refused.status_code, error["code"]) == (409, "stale_version")
    clash = error["clash"]
    assert clash["values"] == caller.get(path).json()
    assert (clash["version"], clash["values"]["title"]) == (2, "First")
    assert clash["saved_at"] == saved["updated_at"]
    assert clash["saved_by"] == {
        "kind": "person",
        "role": "seller_admin",
        "organisation_id": caller.organisation_id,
    }
    assert editor.headers["X-Stub-User"] not in refused.text


def test_a_clash_never_shows_another_organisations_record(caller, outsider) -> None:
    path = f"/notes/{caller.write_note()['id']}"
    caller.send("PATCH", path, {"version": 1, "title": "First"})

    refused = outsider.send("PATCH", path, {"version": 1, "title": "Second"})

    assert refused.status_code == 404
    assert refused.json()["error"]["clash"] is None


def test_other_errors_carry_no_clash(caller) -> None:
    assert caller.get(f"/notes/{uuid4()}").json()["error"]["clash"] is None
