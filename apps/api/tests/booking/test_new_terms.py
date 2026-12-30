"""A shop's pay and limits change only with two people, in good time, and the shop hears of it."""

from datetime import timedelta

import pytest
from devdb.identity import done, refusal
from devdb.places import terms_of

from app.features.identity.domain.notices import Notice
from app.features.locations.wiring import START_NEW_TERMS


def notices(market):
    market.deliver_events()
    market.service.deliver_codes()
    return [
        phone
        for phone, notice in market.service.phone.notices
        if notice is Notice.TERMS_WILL_CHANGE
    ]


@pytest.fixture
def shop(market):
    return market.place(commission="20.00")


class Terms:
    def __init__(self, market, shop):
        self.market, self.path = market, f"/locations/{shop}/terms"
        self.first = market.operations
        self.second = market.service.join(market.admin, "operations")

    def read(self):
        return done(self.first.get(self.path))

    def propose(self, days, person=None, **changes):
        start = self.market.service.clock.now().date() + timedelta(days=days)
        body = terms_of(self.read()["version"], **changes) | {"effective_from": start.isoformat()}
        return (person or self.first).send("PUT", self.path, body)

    def step(self, name, person):
        version = self.read()["version"]
        return person.send("POST", f"{self.path}/{name}", {"version": version})

    def start(self):
        return START_NEW_TERMS.run(
            self.market.service.kernel.transactions, self.market.service.clock
        )


@pytest.fixture
def terms(market, shop) -> Terms:
    return Terms(market, shop)


def commission(found):
    return found["agreed"]["commission"]["amount"]


def test_worse_terms_need_a_second_person_and_a_month(market, terms) -> None:
    before = terms.read()
    assert refusal(terms.propose(29, commission="10.00")) == (422, "terms_notice_too_short")
    proposed = done(terms.propose(30, commission="10.00"))
    assert proposed["agreed"] == before["agreed"]
    assert commission(proposed["next"]) == "10.00"

    assert refusal(terms.step("approve", terms.first)) == (403, "second_person_needed")
    done(terms.step("approve", terms.second))
    assert terms.start() == 0

    market.service.clock.advance(timedelta(days=30))
    terms.first = market.service.sign_in_again(terms.first)
    assert terms.start() == 1
    now = terms.read()
    assert (commission(now), now["next"]) == ("10.00", None)


def test_better_terms_can_start_at_once_and_still_take_two(terms) -> None:
    done(terms.propose(0, commission="25.00"))
    assert terms.start() == 0
    done(terms.step("approve", terms.second))
    assert terms.start() == 1
    assert commission(terms.read()) == "25.00"


@pytest.mark.parametrize("changes", [{"max_parcels": 5}, {"max_parcels": 5000}])
def test_another_limit_is_no_improvement(terms, changes) -> None:
    assert refusal(terms.propose(0, commission="25.00", **changes)) == (
        422,
        "terms_notice_too_short",
    )


def test_a_late_approval_does_not_shorten_the_notice(market, terms) -> None:
    done(terms.propose(30, commission="10.00"))
    market.service.clock.advance(timedelta(days=1))
    second = market.service.sign_in_again(terms.second)
    terms.first = market.service.sign_in_again(terms.first)
    assert refusal(terms.step("approve", second)) == (422, "terms_notice_too_short")


def test_a_new_proposal_needs_a_new_approval(terms) -> None:
    done(terms.propose(0, commission="25.00"))
    done(terms.step("approve", terms.second))
    done(terms.propose(0, commission="95.00"))
    assert terms.start() == 0
    assert terms.read()["next"]["approved_by"] is None


def test_a_proposal_can_be_withdrawn(terms) -> None:
    done(terms.propose(0, commission="25.00"))
    done(terms.step("approve", terms.second))
    done(terms.step("withdraw", terms.first))
    assert terms.start() == 0
    assert refusal(terms.step("withdraw", terms.first)) == (409, "nothing_proposed")


def test_the_people_of_the_shop_hear_when_it_is_agreed(market, query) -> None:
    keeper = market.seller("Duka la Kona")
    host = keeper.organisation_id
    terms = Terms(market, market.place(host_organisation_id=host))
    query(
        f"WITH moved AS (UPDATE organisation SET kind = 'point_host'"  # noqa: S608
        f" WHERE id = '{host}' RETURNING id)"
        " UPDATE organisation_member SET organisation_kind = 'point_host',"
        " role_id = (SELECT id FROM role WHERE key = 'point_staff')"
        " WHERE organisation_id = (SELECT id FROM moved) RETURNING id"
    )

    done(terms.propose(0, commission="25.00"))
    assert notices(market) == []
    done(terms.step("approve", terms.second))
    assert notices(market) == [keeper.phone]
