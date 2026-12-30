"""With two people in a team, nobody is left to decide about what those two did."""

from devdb.identity import done


def sizes(person):
    items = done(person.get("/staff-teams"))["items"]
    return {one["team"]: (one["people"], one["needed"], one["is_enough"]) for one in items}


def test_each_team_needs_three_who_work_here_now(service, admin) -> None:
    assert sizes(admin) == {"support": (0, 3, False), "operations": (0, 3, False)}
    first = service.join(admin, "support")
    service.join(admin, "support")
    operations = service.join(admin, "operations")
    admin = service.fresh(admin)
    assert sizes(admin)["support"] == (2, 3, False)
    assert sizes(admin)["operations"][0] >= 1
    service.join(admin, "support")
    assert sizes(service.fresh(operations))["support"] == (3, 3, True)
    assert first.get("/staff-teams").status_code == 403


def test_somebody_who_is_only_invited_does_not_count(service, admin) -> None:
    service.give_staff(admin, service.new_number(), "support", "Not here yet")
    assert sizes(service.fresh(admin))["support"][0] == 0
