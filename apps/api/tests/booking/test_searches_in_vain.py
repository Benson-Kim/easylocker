"""Staff who try one phone number after another leave a trace each time."""

import pytest
from devdb.identity import done

SEARCHES = ["0799888777", "8777", "Wanjiku", "EL-NOTHING"]


@pytest.fixture
def searched(query):
    def rows():
        return query(
            "SELECT actor_id::text, subject_id::text, snapshot FROM audit_entry"
            " WHERE action = 'parcels.searched' ORDER BY created_at"
        )

    return rows


def test_every_search_that_finds_nothing_is_on_record(trip, searched) -> None:
    support = trip.support()
    me = support.session()["person"]["id"]
    for text in SEARCHES:
        assert done(support.get(f"/parcels?search={text}"))["items"] == []
    kept = searched()
    assert len(kept) == len(SEARCHES)
    for actor, subject, snapshot in kept:
        assert (actor, subject, snapshot["records"]) == (me, me, [])
        assert snapshot["search_by"]
        assert not any(text in str(snapshot) for text in SEARCHES)


def test_a_list_without_a_search_and_a_sellers_own_search_are_not(trip, searched) -> None:
    done(trip.support().get("/parcels"))
    done(trip.seller.get("/parcels?search=0799888777"))
    assert searched() == []


def test_one_that_finds_something_is_recorded_as_before(trip, searched, query) -> None:
    trip.book()
    support = trip.support()
    assert done(support.get("/parcels?search=0712345678"))["items"]
    assert searched() == []
    found = query("SELECT count(*) FROM audit_entry WHERE action = 'parcels.disclosed'")
    assert found == [(1,)]
