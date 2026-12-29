"""With many tasks open, the one that waits longest can be read first."""

from datetime import timedelta

from devdb.identity import done


def test_tasks_are_read_from_either_end(trip, desk) -> None:
    for _ in range(3):
        parcel = trip.at_point(trip.book())
        trip.shop.give(parcel, trip.rider.holder, "HANDOVER", grant_id=None)
        trip.shop.sync()
        trip.clock.advance(timedelta(minutes=5))
    support, path = desk.person(), "/custody-exceptions?limit=2"
    newest = done(support.get("/custody-exceptions"))["items"]
    assert len(newest) >= 3

    first = done(support.get(f"{path}&sort=oldest"))
    rest = done(support.get(f"{path}&sort=oldest&cursor={first['next_cursor']}"))

    seen = [item["id"] for item in first["items"] + rest["items"]]
    assert seen == [item["id"] for item in reversed(newest)][: len(seen)]
    assert support.get("/custody-exceptions?sort=sideways").status_code == 422
