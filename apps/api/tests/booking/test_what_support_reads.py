"""Support reads who gave what to whom by name, and sees which hand-offs people wrote down later."""

from devdb.identity import done


def test_places_in_a_task_are_named_once_each(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    [grant] = trip.shop.armed
    stranger = trip.road.second_desk(trip.point)
    stranger.give(parcel, grant.to_holder, "HANDOVER", grant_id=grant.grant_id)
    stranger.sync()

    seen = done(desk.person().get(f"/custody-exceptions/{desk.found(parcel, 'bad_grant')['id']}"))

    shop = done(trip.market.operations.get(f"/locations/{trip.point}"))
    assert seen["holders"] == [
        {"kind": "LOCATION", "id": trip.point, "name": shop["name"], "area": shop["area"]},
        {"kind": "RECIPIENT", "id": parcel, "name": None, "area": None},
    ]


def test_a_correction_is_shown_as_one_and_names_both_sides(trip, desk) -> None:
    parcel = trip.at_point(trip.book())
    done(desk.correct(parcel, trip.rider.holder))

    for reader in (desk.person(), trip.seller):
        *earlier, last = done(reader.get(f"/parcels/{parcel}"))["handoffs"]
        assert [item["correction_id"] for item in earlier] == [None] * len(earlier)
        assert last["correction_id"] is not None
        assert last["movement"] == "TRANSFER"

    correction = done(desk.person().get(f"/custody-corrections/{last['correction_id']}"))
    assert [(item["kind"], bool(item["name"])) for item in correction["holders"]] == [
        ("LOCATION", True),
        ("RIDER", False),
    ]
    assert correction["evidence"]
