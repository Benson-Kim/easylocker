from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from app.features.parcels.domain import errors, events
from app.features.parcels.domain.facts import (
    AcceptedCustody,
    ConfirmedPair,
    DisposalRule,
    DualApproval,
    ExpiryCheck,
    FeeSettlement,
    PaymentFacts,
    RecipientConsent,
    Resumption,
)
from app.features.parcels.domain.legs import Carrier
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.record import Acceptance
from app.features.parcels.domain.values import ConfirmedPhone, Destination
from easylocker_rules import Decision, Holder

HOUR = timedelta(hours=1)
SECOND = timedelta(seconds=1)
NEW_PHONE = ConfirmedPhone("+254711111111")


def kinds(parcel):
    made = [type(event) for event in parcel.pull_events()]
    return [kind for kind in made if not kind.__name__.startswith("Leg")]


@pytest.fixture
def consent(world):
    return RecipientConsent("consent-1", world.now)


@pytest.fixture
def waiting(world):
    return Parcel(world.record("AT_POINT", pickup_deadline=world.now))


def refuses(parcel, error, action):
    before = parcel.record
    with pytest.raises(error):
        action()
    assert parcel.record is before
    assert parcel.pull_events() == ()


def test_booking_records_the_quote_and_starts_with_the_seller(world):
    parcel = world.booked()
    assert (parcel.status, parcel.holder, parcel.version) == ("BOOKED", world.seller, 1)
    assert parcel.record.price.lines[0].rule.version == 3
    assert [leg.status for leg in parcel.record.route.legs] == ["PLANNED", "PLANNED"]
    assert kinds(parcel) == [events.ParcelBooked]


def test_a_parcel_that_owes_nothing_waits_for_no_payment(world):
    parcel = Parcel.book(world.booking(seller_pays_first=False), world.now)

    assert (parcel.status, parcel.version) == ("READY", 1)
    booked, ready = parcel.pull_events()
    assert (booked.header.to_status, ready.header.to_status) == ("BOOKED", "READY")
    assert (type(ready).__name__, ready.header.from_status) == ("ParcelReady", "BOOKED")


def test_booking_guards(world):
    late = world.now + HOUR
    with pytest.raises(errors.QuoteExpiredError):
        Parcel.book(world.booking(), late)
    Parcel.book(world.booking(), late - SECOND)
    with pytest.raises(errors.ParcelDoesNotFitError) as misfit:
        world.booked(size=replace(world.size, length_mm=601, weight_g=20001))
    assert misfit.value.problems == ("TOO_LARGE", "TOO_HEAVY")
    for wrong in (
        {"destination": world.locker_destination, "expected_on_delivery": world.money(1)},
        {"expected_on_delivery": world.money(1, "RON")},
        {"seller_organisation_id": "seller-2"},
        {"parcel_id": ""},
    ):
        with pytest.raises(errors.InvalidParcelDataError):
            world.booked(**wrong)
    with pytest.raises(errors.NaiveTimeError):
        Parcel.book(world.booking(), datetime(2030, 3, 4))


@pytest.mark.parametrize("amount", ["50.00", "249.99"])
def test_the_whole_price_is_owed_and_not_only_our_own_fee(world, amount):
    parcel = world.booked()
    parcel.pull_events()
    assert parcel.record.price.owed == world.money(250)
    short = FeeSettlement("FEE_BALANCE", "balance-1", world.money(amount))
    refuses(parcel, errors.PaymentOutstandingError, lambda: parcel.confirm_fee(short, world.now))


def test_a_parcel_booked_before_the_price_was_kept_owes_the_fee_it_was_told(world):
    booked = world.booked().record
    parcel = Parcel(replace(booked, price=replace(booked.price, asked=None)))
    parcel.confirm_fee(world.settlement(50), world.now)
    assert parcel.status == "READY"


def first_parcel(world, destination, drop_off=None):
    """One of a seller's first, whose contents someone at a staffed point has to see."""
    acceptance = Acceptance("Kilimani", drop_off, contents_check_required=True)
    parcel = world.ready(destination, direct=True, acceptance=acceptance)
    parcel.pull_events()
    return parcel


def test_a_first_parcel_is_handed_in_at_its_drop_off_and_nowhere_else(world):
    elsewhere = Holder("LOCATION", "point-2")
    for taker in (world.rider, world.hub, elsewhere):
        parcel = first_parcel(world, world.door_destination, "point-1")
        refuses(
            parcel,
            errors.ContentsNotSeenError,
            lambda p=parcel, to=taker: world.move(p, "COLLECT", to),
        )
    parcel = first_parcel(world, world.door_destination, "point-1")
    world.move(parcel, "COLLECT", world.point)
    world.move(parcel, "TRANSFER", world.rider)
    world.move(parcel, "HANDOVER", world.recipient)
    assert parcel.status == "DELIVERED"


def test_a_first_parcel_may_also_be_handed_in_at_its_destination_point(world):
    parcel = first_parcel(world, world.point_destination, "point-2")
    world.move(parcel, "COLLECT", world.point)
    assert parcel.status == "AT_POINT"


def test_a_first_parcel_that_a_rider_fetched_still_passes_its_point(world):
    parcel = first_parcel(world, world.point_destination)
    world.move(parcel, "COLLECT", world.rider)
    parcel.pull_events()
    refuses(
        parcel,
        errors.ContentsNotSeenError,
        lambda: world.move(parcel, "HANDOVER", world.recipient),
    )
    to_a_door = world.redirect_offer(world.door_destination)
    consent = RecipientConsent("consent-1", world.now)
    refuses(
        parcel,
        errors.ContentsNotSeenError,
        lambda: parcel.redirect(to_a_door, consent, world.now),
    )

    world.move(parcel, "TRANSFER", world.point)
    world.move(parcel, "HANDOVER", world.recipient)
    assert parcel.status == "DELIVERED"


def test_a_person_may_accept_what_nobody_saw(world):
    parcel = first_parcel(world, world.door_destination, "point-1")
    decided = world.facts(decided_by_person=True)
    world.move(parcel, "COLLECT", world.rider, facts=decided)
    assert parcel.holder == world.rider


def test_an_unpaid_parcel_is_not_collected(world):
    unpaid = world.facts(payments=PaymentFacts(False, False, None))
    for parcel in (world.booked(), world.ready()):
        parcel.pull_events()
        refuses(
            parcel,
            errors.PaymentOutstandingError,
            lambda p=parcel: world.move(p, "COLLECT", world.rider, facts=unpaid),
        )
    booked = world.booked()
    booked.pull_events()
    world.move(booked, "COLLECT", world.rider)
    assert kinds(booked) == [events.CustodyChanged, events.ParcelReady, events.ParcelCollected]


@pytest.mark.parametrize(
    "state", ["IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "AT_POINT", "IN_LOCKER", "EXPIRED"]
)
def test_every_release_checks_payment(world, state):
    for expected, payments in (
        (0, PaymentFacts(False, False, None)),
        (0, PaymentFacts(True, True, None)),
        (100, PaymentFacts(True, False, None)),
        (100, PaymentFacts(True, False, "EXPECTED")),
        (100, PaymentFacts(True, False, "CLAIMED_PAID")),
        (100, PaymentFacts(True, False, "DISPUTED")),
    ):
        if expected and state == "IN_LOCKER":
            continue
        parcel = Parcel(world.record(state, expected_on_delivery=world.money(expected)))
        facts = world.facts(payments=payments)
        refuses(
            parcel,
            errors.PaymentOutstandingError,
            lambda p=parcel, f=facts: world.move(p, "HANDOVER", world.recipient, facts=f),
        )
    for status in ("CONFIRMED", "WAIVED"):
        owed = world.money(0 if state == "IN_LOCKER" else 100)
        parcel = Parcel(world.record(state, expected_on_delivery=owed))
        settled = world.facts(payments=PaymentFacts(True, False, status))
        world.move(parcel, "HANDOVER", world.recipient, facts=settled)
        assert parcel.status == "DELIVERED"


def test_phone_correction_stops_when_the_final_leg_starts(world, consent):
    parcel = world.ready(world.door_destination)
    world.move(parcel, "COLLECT", world.rider)
    parcel.correct_recipient_phone(NEW_PHONE, world.now)
    assert parcel.record.recipient.phone == NEW_PHONE
    assert parcel.record.recipient.name == "Achieng"
    world.move(parcel, "TRANSFER", world.hub)
    parcel.correct_recipient_phone(NEW_PHONE, world.now)
    world.move(parcel, "TRANSFER", world.other_rider)
    parcel.redirect(world.redirect_offer(), consent, world.now)
    parcel.pull_events()
    refuses(
        parcel,
        errors.FinalLegStartedError,
        lambda: parcel.correct_recipient_phone(NEW_PHONE, world.now),
    )


def test_door_delivery_with_a_failed_attempt(world):
    parcel = world.ready(world.door_destination)
    world.move(parcel, "COLLECT", world.rider)
    parcel.pull_events()
    refuses(parcel, errors.LegOutOfOrderError, lambda: parcel.start_final_leg(world.now))
    world.move(parcel, "TRANSFER", world.hub)
    world.move(parcel, "TRANSFER", world.other_rider)
    parcel.start_final_leg(world.now)
    world.visit(parcel, "NOT_ANSWERING")
    assert parcel.record.failed_attempts == 1
    parcel.start_final_leg(world.now)
    world.move(parcel, "HANDOVER", world.recipient)
    assert [leg.status for leg in parcel.record.route.legs] == ["DONE", "DONE"]


def test_the_final_leg_needs_the_accepted_rider_and_a_door(world):
    unassigned = Parcel(world.record("IN_TRANSIT", world.door_destination, "assigned"))
    unassigned.fail_leg("leg-final", "BREAKDOWN", "leg-new", world.now)
    unassigned.pull_events()
    refuses(
        unassigned,
        errors.DeliveryJobNotAcceptedError,
        lambda: unassigned.start_final_leg(world.now),
    )
    unassigned.assign_leg("leg-new", Carrier("carrier-1", "rider-1"), world.now)
    unassigned.start_final_leg(world.now)

    to_point = Parcel(world.record("IN_TRANSIT", route="assigned"))
    at_desk = Parcel(
        world.record("IN_TRANSIT", world.door_destination, "assigned", holder=world.hub)
    )
    no_legs = Parcel(world.record("IN_TRANSIT", world.door_destination, "none"))
    for parcel in (to_point, at_desk, no_legs):
        refuses(parcel, errors.GuardRefusedError, lambda p=parcel: p.start_final_leg(world.now))


def test_redirect(world, consent):
    parcel = world.ready(world.door_destination)
    world.move(parcel, "COLLECT", world.rider)
    parcel.pull_events()
    full = world.redirect_offer(has_capacity=False)
    small = world.redirect_offer(size_limit=replace(world.limit, weight_g=1))
    refuses(parcel, errors.NoCapacityError, lambda: parcel.redirect(full, consent, world.now))
    refuses(
        parcel, errors.ParcelDoesNotFitError, lambda: parcel.redirect(small, consent, world.now)
    )
    parcel.redirect(world.redirect_offer(world.point_destination), consent, world.now)
    assert parcel.status == "IN_TRANSIT"
    assert parcel.record.redirect_consent_at == world.now
    legs = parcel.record.route.legs
    assert [leg.status for leg in legs] == ["IN_PROGRESS", "SUPERSEDED", "PLANNED"]
    world.move(parcel, "TRANSFER", world.point)
    assert parcel.status == "AT_POINT"


def test_redirect_cannot_take_pay_on_delivery_to_a_locker_or_undo_a_return(world, consent):
    owed = Parcel(world.record("IN_TRANSIT", expected_on_delivery=world.money(100)))
    to_locker = world.redirect_offer(world.locker_destination)
    refuses(
        owed, errors.InvalidParcelDataError, lambda: owed.redirect(to_locker, consent, world.now)
    )
    going_back = Parcel(world.record("IN_TRANSIT", route="return"))
    refuses(
        going_back,
        errors.GuardRefusedError,
        lambda: going_back.redirect(world.redirect_offer(), consent, world.now),
    )


def test_arrival_at_the_point_sets_the_deadline_and_flags_lost_capacity(world):
    parcel = Parcel(world.record("IN_TRANSIT", deadline_extensions=2))
    refuses(
        parcel,
        errors.MissingFactError,
        lambda: world.move(parcel, "TRANSFER", world.point, facts=world.facts(arrival=None)),
    )
    full = world.arrival(capacity_reserved=False)
    world.move(parcel, "TRANSFER", world.point, facts=world.facts(arrival=full))
    assert parcel.record.pickup_deadline == full.pickup_deadline
    assert parcel.record.deadline_extensions == 0
    (arrived,) = [e for e in parcel.pull_events() if isinstance(e, events.ParcelAtPoint)]
    assert arrived.over_capacity


def test_dropping_off_at_the_destination_point_arrives_at_once(world):
    parcel = world.ready(direct=True)
    parcel.pull_events()
    world.move(parcel, "COLLECT", world.point)
    assert parcel.status == "AT_POINT"
    assert parcel.record.route.legs[0].status == "DONE"
    assert kinds(parcel) == [events.CustodyChanged, events.ParcelCollected, events.ParcelAtPoint]


@pytest.mark.parametrize(
    "wrong",
    [
        {"reserved_for_parcel": False},
        {"opened": False},
        {"closed": False},
        {"item_inside": False},
        {"location_id": "locker-2"},
    ],
)
def test_a_deposit_needs_the_right_door_events(world, wrong):
    parcel = Parcel(world.record("IN_TRANSIT", world.locker_destination))
    facts = world.facts(door=world.door(**wrong))
    refuses(
        parcel,
        errors.DoorEvidenceError,
        lambda: world.move(parcel, "DEPOSIT", world.compartment, facts=facts),
    )


def test_a_deposit_without_a_sensor_is_accepted(world):
    parcel = Parcel(world.record("IN_TRANSIT", world.locker_destination))
    blind = world.facts(door=world.door(item_inside=None))
    world.move(parcel, "DEPOSIT", world.compartment, facts=blind)
    assert parcel.status == "IN_LOCKER"


def test_put_back_in_a_locker_needs_the_item_inside(world):
    parcel = Parcel(world.record("IN_LOCKER", world.locker_destination))
    world.move(parcel, "HANDOVER", world.recipient)
    parcel.pull_events()
    for wrong in ({"closed": False}, {"item_inside": None}, {"item_inside": False}):
        facts = world.facts(door=world.door(**wrong))
        refuses(
            parcel,
            errors.DoorEvidenceError,
            lambda f=facts: world.move(parcel, "PUT_BACK", world.compartment, facts=f),
        )
    refuses(
        parcel,
        errors.WrongPartyError,
        lambda: world.move(parcel, "PUT_BACK", world.point),
    )
    world.move(parcel, "PUT_BACK", world.compartment)
    assert (parcel.status, parcel.holder) == ("DISPUTED", world.compartment)
    assert parcel.record.delivery is None
    parcel.attach_case("case-9", world.now)
    parcel.resolve_dispute_and_resume("case-9", Resumption(), world.now)
    assert parcel.status == "IN_LOCKER"


def test_resolving_a_dispute_gives_back_the_time_it_took(world):
    parcel = Parcel(world.record("AT_POINT"))
    deadline = parcel.record.pickup_deadline
    parcel.open_dispute("case-1", "DAMAGED", world.now)
    parcel.pull_events()
    later = world.now + 5 * HOUR
    refuses(
        parcel,
        errors.GuardRefusedError,
        lambda: parcel.resolve_dispute_and_resume("case-2", Resumption(), later),
    )
    parcel.resolve_dispute_and_resume("case-1", Resumption(), later)
    assert parcel.record.pickup_deadline == deadline + 5 * HOUR


def test_a_disputed_parcel_that_moves_resumes_where_it_is(world):
    parcel = Parcel(world.record("DISPUTED"))
    world.move(parcel, "TRANSFER", world.hub)
    assert (parcel.status, parcel.holder) == ("DISPUTED", world.hub)
    parcel.resolve_dispute_and_resume("case-1", world.resumption(parcel), world.now)
    assert parcel.status == "AT_HUB"


def test_expiry_boundaries(world, waiting):
    refuses(
        waiting,
        errors.DeadlineNotReachedError,
        lambda: waiting.expire(ExpiryCheck(HOUR, HOUR), world.now + HOUR - SECOND),
    )
    started = ExpiryCheck(timedelta(0), HOUR, handover_started_at=world.now - SECOND)
    refuses(
        waiting,
        errors.HandoverInProgressError,
        lambda: waiting.expire(started, world.now + HOUR - 2 * SECOND),
    )
    waiting.expire(started, world.now + HOUR - SECOND)
    assert waiting.status == "EXPIRED"


def test_expiry_counts_paused_time(world, waiting):
    waiting.expire(ExpiryCheck(HOUR, HOUR), world.now + HOUR)
    assert waiting.record.deadline_paused == HOUR


def test_extension_limits(world, waiting):
    for by, terms, error in (
        (HOUR, world.extension(has_space=False), errors.ExtensionRefusedError),
        (HOUR, world.extension(max_extensions=0), errors.ExtensionRefusedError),
        (timedelta(0), world.extension(), errors.InvalidParcelDataError),
    ):
        refuses(waiting, error, lambda b=by, t=terms: waiting.extend_deadline(b, t, world.now))
    late = world.now + 2 * HOUR
    once = world.extension(max_extensions=1)
    refuses(
        waiting, errors.ExtensionRefusedError, lambda: waiting.extend_deadline(HOUR, once, late)
    )
    waiting.extend_deadline(HOUR, once, world.now)
    assert waiting.record.pickup_deadline == world.now + HOUR
    waiting.pull_events()
    refuses(
        waiting,
        errors.ExtensionRefusedError,
        lambda: waiting.extend_deadline(HOUR, once, world.now),
    )


def test_a_return_on_the_way_needs_the_attempts_used_up(world):
    parcel = Parcel(world.record("IN_TRANSIT", failed_attempts=1))
    leg = world.return_leg()
    refuses(
        parcel,
        errors.ReturnNotAllowedError,
        lambda: parcel.plan_return(leg, "ATTEMPTS_EXHAUSTED", 2, world.now),
    )
    parcel.plan_return(leg, "ATTEMPTS_EXHAUSTED", 1, world.now)
    assert parcel.status == "IN_TRANSIT"
    assert parcel.record.route.open_return_leg.id == "leg-return"
    foreign = replace(leg, id="leg-x", to_place=replace(leg.to_place, id="seller-2"))
    parcel.pull_events()
    refuses(
        parcel,
        errors.InvalidParcelDataError,
        lambda: parcel.plan_return(foreign, "ATTEMPTS_EXHAUSTED", 1, world.now),
    )


def test_a_return_needs_its_own_leg_and_seller(world):
    unplanned = Parcel(world.record("EXPIRED"))
    refuses(unplanned, errors.UnknownLegError, lambda: world.move(unplanned, "RETURN", world.rider))
    parcel = Parcel(world.record("EXPIRED", route="return"))
    refuses(
        parcel,
        errors.UnknownLegError,
        lambda: world.move(parcel, "RETURN", world.rider, leg_id="leg-final"),
    )
    world.move(parcel, "RETURN", world.rider, leg_id="leg-return")
    world.move(parcel, "RETURN", world.hub, leg_id="leg-return")
    assert kinds(parcel) == [events.CustodyChanged, events.ParcelReturning, events.CustodyChanged]
    refuses(
        parcel,
        errors.WrongPartyError,
        lambda: world.move(parcel, "RETURN_HANDOVER", replace(world.seller, id="seller-2")),
    )
    world.move(parcel, "RETURN_HANDOVER", world.seller)
    assert parcel.record.returned_at == world.now
    assert parcel.record.route.legs[-1].status == "DONE"


def test_unclaimed_goods(world):
    parcel = Parcel(world.record("EXPIRED"))
    refuses(
        parcel,
        errors.ApprovalMissingError,
        lambda: world.move(
            parcel, "TAKE_CUSTODY", world.operator, facts=world.facts(approval=None)
        ),
    )
    taken = world.now + 3 * HOUR
    world.move(parcel, "TAKE_CUSTODY", world.operator, now=taken)
    assert parcel.record.in_custody_since == taken
    parcel.pull_events()
    rule = DisposalRule("KE", 24 * HOUR)
    due = taken + 24 * HOUR
    for allowed_by, at in ((None, due), (rule, due - SECOND)):
        refuses(
            parcel,
            errors.DisposalNotAllowedError,
            lambda r=allowed_by, t=at: parcel.dispose(r, world.approval, t),
        )
    parcel.dispose(rule, world.approval, due)
    assert (parcel.status, parcel.holder) == ("DISPOSED", world.operator)


def test_two_different_people_must_approve():
    for first, second, reason in (("a", "a", "OTHER"), ("a", "", "OTHER"), ("a", "b", "why")):
        with pytest.raises(errors.InvalidParcelDataError):
            DualApproval(first, second, reason)


def test_custody_is_refused_for_another_parcel_or_an_old_holder(world):
    parcel = Parcel(world.record("IN_TRANSIT"))
    for wrong, error in (
        ({"parcel_id": "parcel-2"}, errors.DecisionMismatchError),
        ({"from_holder": world.other_rider}, errors.StaleDecisionError),
    ):
        refuses(
            parcel,
            error,
            lambda w=wrong: world.move(parcel, "TRANSFER", world.hub, **w),
        )


def test_only_an_accepted_decision_can_be_applied_or_confirmed(world):
    accepted = world.accepted(Parcel(world.record("IN_TRANSIT")), "TRANSFER", world.hub)
    for outcome in ("DUPLICATE", "PENDING", "CONFLICT", "QUARANTINED"):
        with pytest.raises(errors.DecisionMismatchError):
            AcceptedCustody(
                accepted.event, Decision(outcome, movement="TRANSFER"), "device-1", world.now
            )
    for decision in (Decision("DUPLICATE"), accepted.decision):
        with pytest.raises(errors.DecisionMismatchError):
            ConfirmedPair(accepted.event, decision)


def test_a_confirmation_must_name_the_same_holders(world):
    parcel = Parcel(world.record("IN_TRANSIT"))
    event = world.move(parcel, "TRANSFER", world.hub, flags=("UNCONFIRMED",))
    parcel.pull_events()
    pair = Decision("DUPLICATE", flags=("CONFIRMS_PAIR",), reported_by="RECEIVING")
    for wrong in (replace(event, to_holder=world.point), replace(event, parcel_id="parcel-2")):
        refuses(
            parcel,
            errors.DecisionMismatchError,
            lambda e=wrong: parcel.confirm_handover(ConfirmedPair(e, pair), world.now),
        )


def test_a_stored_record_that_breaks_an_invariant_is_not_loaded(world):
    for state, wrong in (
        ("DELIVERED", {"holder": world.point}),
        ("DELIVERED", {"delivery": None}),
        ("DISPUTED", {"dispute": None}),
        ("AT_POINT", {"pickup_deadline": None}),
        ("IN_CUSTODY", {"in_custody_since": None}),
        ("READY", {"version": 0}),
        ("RETURNED", {"holder": Holder("SELLER", "seller-2")}),
        ("DELIVERED", {"holder": Holder("RECIPIENT", "parcel-2")}),
        ("AT_POINT", {"holder": world.hub}),
        ("IN_LOCKER", {"expected_on_delivery": world.money(1)}),
    ):
        with pytest.raises(errors.BrokenRecordError):
            Parcel(world.record(state, **wrong))


def test_a_redirect_offer_must_be_consistent(world):
    with pytest.raises(errors.InvalidParcelDataError):
        world.redirect_offer(destination=Destination("DOOR"))
