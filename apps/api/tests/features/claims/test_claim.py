from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.features.claims.domain.claim import Answer, AtBooking, Claim, Clocks, Paid
from app.features.claims.domain.kinds import (
    ClaimKind,
    ClaimStatus,
    LookBecause,
    NoLimit,
    NotPaid,
    Part,
    Side,
    TermsOf,
)
from app.shared.errors import AppError

NOW = datetime(2030, 1, 15, 9, tzinfo=timezone.utc)
CLOCKS = Clocks(*(timedelta(days=days) for days in (7, 7, 60, 90)))
SUPPORT, FINANCE, OTHER, FOURTH, FIFTH = (uuid4() for _ in range(5))


def booked(declared="8000", limit="5000", price="300"):
    return AtBooking(
        Decimal(declared) if declared else None,
        Decimal(limit) if limit else None,
        Decimal(price),
        "KES",
        None,
        is_sealed=False,
    )


def claim(**more):
    told = Claim.tell(
        uuid4(), uuid4(), ClaimKind.LOST, Side.SELLER, more.pop("booked", booked()), CLOCKS, NOW
    )
    told.papers_complete(CLOCKS, NOW)
    return told


def answer(proven="6000", **more):
    said = {
        "not_paid": None,
        "no_limit": None,
        "terms_of": TermsOf.OURS,
        "reason": "Lost on the road",
        **more,
    }
    return Answer(Decimal(proven), **said)


def approved(**more):
    one = claim(**more)
    one.prepare(answer(), SUPPORT, NOW)
    one.decide(FINANCE, CLOCKS, NOW)
    return one


def code(call, *args, **more) -> str:
    with pytest.raises(AppError) as refused:
        call(*args, **more)
    return refused.value.code


@pytest.mark.parametrize(
    ("proven", "declared", "limit", "why", "goods"),
    [
        ("6000", "8000", "5000", None, "5000"),
        ("3000", "8000", "5000", None, "3000"),
        ("6000", "2000", "5000", None, "2000"),
        ("6000", None, None, None, "6000"),
        ("6000", "8000", "5000", NoLimit.THEFT_BY_OUR_SIDE, "6000"),
        ("9000", "8000", "5000", NoLimit.NO_RIGHT_CODE, "8000"),
    ],
)
def test_the_lowest_of_what_was_proven_declared_and_agreed(proven, declared, limit, why, goods):
    one = claim(booked=booked(declared, limit))
    evidence = "Folder 3" if why else None
    one.prepare(answer(proven, no_limit=why, evidence=evidence), SUPPORT, NOW)
    assert (one.goods, one.price) == (Decimal(goods), Decimal("300"))


def test_what_people_fight_about_needs_evidence_and_two_people() -> None:
    for more in (
        {"not_paid": NotPaid.REFUSED_GOODS},
        {"not_paid": NotPaid.FALSE_CONTENTS},
        {"no_limit": NoLimit.GROSS_CARELESSNESS},
    ):
        assert code(answer, **more) == "evidence_needed"
    one = claim()
    refusal = answer(not_paid=NotPaid.REFUSED_GOODS, evidence="Folder 3")
    one.prepare(refusal, SUPPORT, NOW)
    for _ in range(2):
        assert code(one.decide, SUPPORT, CLOCKS, NOW) == "second_person_needed"
    one.decide(FINANCE, CLOCKS, NOW)
    assert (one.status, one.left()) == (ClaimStatus.REFUSED, {})


def test_an_owners_matter_takes_two_who_decide() -> None:
    one = claim()
    one.prepare(answer(no_limit=NoLimit.THEFT_BY_OUR_SIDE, evidence="Film"), SUPPORT, NOW)
    one.decide(FINANCE, CLOCKS, NOW)
    assert (one.status, one.left()) == (ClaimStatus.HALF_DECIDED, {})
    for person in (SUPPORT, FINANCE):
        assert code(one.decide, person, CLOCKS, NOW) == "second_person_needed"
    one.decide(OTHER, CLOCKS, NOW)
    assert one.status is ClaimStatus.APPROVED
    for person in (SUPPORT, FINANCE, OTHER):
        assert code(one.require_other_payer, person) == "other_person_pays"
    one.require_other_payer(FOURTH)


def test_after_an_objection_only_others_decide() -> None:
    one = claim()
    one.prepare(answer(not_paid=NotPaid.NO_LOSS), SUPPORT, NOW)
    one.decide(FINANCE, CLOCKS, NOW)
    one.object(CLOCKS, NOW + timedelta(days=1))
    assert one.decide_by == NOW + timedelta(days=8)
    for person in (SUPPORT, FINANCE):
        assert code(one.prepare, answer(), person, NOW) == "third_person_needed"
    one.prepare(answer(), OTHER, NOW)
    assert code(one.decide, FINANCE, CLOCKS, NOW) == "third_person_needed"
    one.decide(FOURTH, CLOCKS, NOW)
    assert one.people == {SUPPORT, FINANCE, OTHER, FOURTH}


def paid(part, reference="R1", by=None):
    return Paid(part, reference, NOW, by)


def test_each_part_is_paid_once() -> None:
    one = approved()
    assert one.left() == {Part.GOODS: Decimal("5000"), Part.PRICE: Decimal("300")}
    assert one.was_paid(paid(Part.GOODS), in_doubt=False, now=NOW)
    assert not one.was_paid(paid(Part.GOODS), in_doubt=False, now=NOW)
    second = paid(Part.GOODS, "R2")
    assert code(one.was_paid, second, in_doubt=False, now=NOW) == "paid_already"
    assert one.left() == {Part.PRICE: Decimal("300")}
    assert code(one.object, CLOCKS, NOW) == "already_paid"
    one.was_paid(paid(Part.PRICE, "R3"), in_doubt=False, now=NOW)
    assert (one.status, one.look_because) == (ClaimStatus.PAID, None)


def test_money_that_is_gone_is_never_called_unpaid() -> None:
    one = approved()
    one.object(CLOCKS, NOW)
    one.was_paid(paid(Part.GOODS), in_doubt=False, now=NOW)
    assert (one.status, one.look_because) == (ClaimStatus.READY, LookBecause.PAID_IN_DOUBT)
    assert code(one.looked, SUPPORT, NOW) == "third_person_needed"
    one.looked(FIFTH, NOW)
    one.prepare(answer(), OTHER, NOW)
    one.decide(FOURTH, CLOCKS, NOW)
    assert one.left() == {Part.PRICE: Decimal("300")}

    doubted = approved()
    doubted.was_paid(paid(Part.GOODS), in_doubt=True, now=NOW)
    assert doubted.look_because is LookBecause.PAID_IN_DOUBT


def test_telling_again_never_makes_a_second_payment() -> None:
    one = approved()
    for part in Part:
        one.was_paid(paid(part, part.value), in_doubt=False, now=NOW)
    one.tell_again(ClaimKind.DAMAGED, Side.SELLER, CLOCKS, NOW)
    assert (one.status, one.left()) == (ClaimStatus.PAID, {})
    assert one.look_because is LookBecause.TOLD_AFTER_PAYMENT

    closed = claim()
    closed.found(NOW)
    assert closed.status is ClaimStatus.CLOSED
    later = NOW + timedelta(days=20)
    closed.tell_again(ClaimKind.DAMAGED, Side.SELLER, CLOCKS, later)
    assert (closed.status, closed.wall_at) == (ClaimStatus.OPEN, later + timedelta(days=90))


def test_the_clocks_run_from_the_papers_and_never_past_the_wall() -> None:
    one = claim()
    assert one.due_at() == NOW + timedelta(days=7)
    one.prepare(answer(), SUPPORT, NOW)
    one.decide(FINANCE, CLOCKS, NOW + timedelta(days=5))
    assert one.pay_by == NOW + timedelta(days=12)
    slow = Claim.tell(uuid4(), uuid4(), ClaimKind.LOST, Side.BUYER, booked(), CLOCKS, NOW)
    assert slow.due_at() == NOW + timedelta(days=60)
    slow.papers_complete(CLOCKS, NOW + timedelta(days=88))
    assert slow.decide_by == NOW + timedelta(days=90)
