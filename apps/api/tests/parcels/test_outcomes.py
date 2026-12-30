import re
from dataclasses import fields, is_dataclass, replace
from datetime import datetime, timedelta

import pytest

from app.features.parcels.domain import errors, events
from app.features.parcels.domain.facts import (
    AcceptedCustody,
    ApprovedClaim,
    Arrival,
    ConfirmedPair,
    DisposalRule,
    DualApproval,
    ExpiryCheck,
    FailedVisit,
    FeeSettlement,
    PaymentFacts,
    RecipientConsent,
    Resumption,
    VisitRules,
)
from app.features.parcels.domain.legs import Carrier
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.record import Dispute, DoorRefusal
from app.features.parcels.domain.return_request import ReturnGrounds
from app.features.parcels.domain.values import ConfirmedPhone, Destination, Place
from easylocker_rules import CustodyEvent, Decision, Holder

HOUR = timedelta(hours=1)
CONFIRMS = Decision("DUPLICATE", flags=("CONFIRMS_PAIR",), reported_by="RECEIVING")


def made(parcel, kind):
    return [event for event in parcel.pull_events() if isinstance(event, kind)]


def refuses(parcel, error, action):
    before = parcel.record
    with pytest.raises(error):
        action()
    assert parcel.record is before
    assert parcel.pull_events() == ()


def collected(world, destination=None, **changes):
    parcel = world.ready(destination, **changes)
    world.move(parcel, "COLLECT", world.rider)
    parcel.pull_events()
    return parcel


def every_kind(base):
    for kind in base.__subclasses__():
        yield kind
        yield from every_kind(kind)


# Families of errors


def test_every_error_asks_for_exactly_one_reaction():
    families = (errors.InvalidParcelDataError, errors.RefusedError, errors.SystemFaultError)
    for kind in every_kind(errors.ParcelError):
        assert sum(issubclass(kind, family) for family in families) == 1, kind


def test_faults_of_our_own_are_never_refusals(world):
    parcel = collected(world)
    late = world.accepted(parcel, "TRANSFER", world.hub, from_holder=world.other_rider)
    for action in (
        lambda: world.move(parcel, "TRANSFER", world.point, facts=world.facts(arrival=None)),
        lambda: parcel.apply_custody(late, world.facts(), world.now),
        lambda: world.move(parcel, "TRANSFER", world.hub, movement="HANDOVER"),
        lambda: world.move(parcel, "TRANSFER", world.hub, now=datetime(2030, 3, 4)),
    ):
        refuses(parcel, errors.SystemFaultError, action)


# Going back


@pytest.mark.parametrize("reason", ["DESTINATION_UNAVAILABLE", "REFUSED_BY_RECIPIENT"])
@pytest.mark.parametrize("destination", ["point_destination", "locker_destination"])
def test_a_parcel_on_its_way_can_be_sent_back(world, reason, destination):
    parcel = collected(world, getattr(world, destination))
    parcel.plan_return(world.return_leg(), reason, 3, world.now)
    assert [event.reason for event in made(parcel, events.ReturnPlanned)] == [reason]
    world.move(parcel, "RETURN", world.other_rider, leg_id="leg-return")
    world.move(parcel, "RETURN_HANDOVER", world.seller, leg_id="leg-return")
    assert (parcel.status, parcel.holder) == ("RETURNED", world.seller)


@pytest.mark.parametrize(
    ("state", "destination", "reason"),
    [
        ("IN_TRANSIT", "door_destination", "DESTINATION_UNAVAILABLE"),
        ("IN_TRANSIT", "point_destination", "UNCLAIMED"),
        ("AT_HUB", "point_destination", "REPLANNED"),
        ("EXPIRED", "point_destination", "ATTEMPTS_EXHAUSTED"),
        ("RETURNING", "point_destination", "UNCLAIMED"),
        ("IN_CUSTODY", "point_destination", "REFUSED_BY_RECIPIENT"),
    ],
)
def test_a_return_reason_must_fit(world, state, destination, reason):
    parcel = Parcel(world.record(state, getattr(world, destination), failed_attempts=9))
    refuses(
        parcel,
        errors.ReturnNotAllowedError,
        lambda: parcel.plan_return(world.return_leg(), reason, 1, world.now),
    )


def test_a_return_plan_is_checked(world):
    parcel = Parcel(world.record("EXPIRED"))
    good = world.return_leg()
    for leg, reason, limit in (
        (good, "UNCLAIMED", 0),
        (good, "BORED", 1),
        (replace(good, kind="FINAL"), "UNCLAIMED", 1),
        (replace(good, price=world.money(1, "RON")), "UNCLAIMED", 1),
    ):
        refuses(
            parcel,
            errors.InvalidParcelDataError,
            lambda x=leg, r=reason, n=limit: parcel.plan_return(x, r, n, world.now),
        )


def test_an_offline_return_on_a_replaced_leg_still_applies(world):
    parcel = Parcel(world.record("EXPIRED", route="return"))
    parcel.fail_leg("leg-return", "BREAKDOWN", "leg-new", world.now)
    parcel.pull_events()
    world.move(parcel, "RETURN", world.rider, leg_id="leg-return")
    assert (parcel.status, parcel.holder) == ("RETURNING", world.rider)
    assert parcel.record.route.leg("leg-new").status == "IN_PROGRESS"
    assert made(parcel, events.CustodyChanged)[0].leg_id == "leg-new"


def test_return_handover_needs_a_planned_return_leg(world):
    for state in ("IN_TRANSIT", "AT_HUB", "AT_POINT", "EXPIRED", "RETURNING"):
        parcel = Parcel(world.record(state))
        refuses(
            parcel,
            errors.UnknownLegError,
            lambda p=parcel: world.move(p, "RETURN_HANDOVER", world.seller),
        )


def test_reclaimed_goods_leave_custody(world):
    parcel = Parcel(world.record("IN_CUSTODY", route="return"))
    world.move(parcel, "RETURN", world.rider, leg_id="leg-return")
    assert parcel.record.in_custody_since is None


# Disputes


def put_back_at_the_hub(world):
    parcel = collected(world, world.door_destination)
    world.move(parcel, "TRANSFER", world.hub)
    world.move(parcel, "HANDOVER", world.recipient)
    world.move(parcel, "PUT_BACK", world.hub)
    parcel.attach_case("case-1", world.now)
    parcel.pull_events()
    return parcel


def test_a_hub_put_back_resumes_only_with_a_leg_to_travel(world):
    parcel = put_back_at_the_hub(world)
    leg = world.final_leg(parcel)

    def resume(final_leg):
        return lambda: parcel.resolve_dispute_and_resume(
            "case-1", Resumption(final_leg=final_leg), world.now
        )

    refuses(parcel, errors.NoOpenLegError, resume(None))
    for wrong in (
        replace(leg, to_place=Place("ADDRESS", "address-2")),
        replace(leg, from_place=Place("LOCATION", "hub-2")),
        replace(leg, kind="LINE_HAUL"),
        replace(leg, price=world.money(1, "RON")),
    ):
        refuses(parcel, errors.InvalidParcelDataError, resume(wrong))
    resume(leg)()
    assert parcel.status == "AT_HUB"
    world.move(parcel, "TRANSFER", world.rider)
    parcel.start_final_leg(world.now)
    world.move(parcel, "HANDOVER", world.recipient)
    assert parcel.status == "DELIVERED"


def test_a_hub_put_back_can_go_back_to_the_seller(world):
    parcel = put_back_at_the_hub(world)
    parcel.resolve_dispute_with_return("case-1", world.return_leg(), world.now)
    assert made(parcel, events.ReturnPlanned)[0].reason == "DISPUTE_DECIDED"
    assert parcel.record.route.open_return_leg.id == "leg-return"


def test_a_leg_is_not_added_when_there_is_one(world):
    parcel = Parcel(world.record("DISPUTED"))
    extra = Resumption(final_leg=world.final_leg(parcel))
    refuses(
        parcel,
        errors.InvalidParcelDataError,
        lambda: parcel.resolve_dispute_and_resume("case-1", extra, world.now),
    )


def test_only_the_attached_case_decides_a_put_back(world):
    parcel = Parcel(world.record("DELIVERED"))
    synced = world.now + 9 * HOUR
    world.move(parcel, "PUT_BACK", world.point, now=synced)
    assert parcel.record.dispute.opened_at == synced
    parcel.pull_events()
    refuses(
        parcel,
        errors.CaseMismatchError,
        lambda: parcel.resolve_dispute_and_resume("case-7", Resumption(), synced),
    )
    parcel.attach_case("case-1", synced)
    assert [event.case_id for event in made(parcel, events.DisputeCaseAttached)] == ["case-1"]
    refuses(parcel, errors.CaseMismatchError, lambda: parcel.attach_case("case-2", synced))
    refuses(
        parcel,
        errors.CaseMismatchError,
        lambda: parcel.resolve_dispute_with_return("case-2", world.return_leg(), synced),
    )


def test_a_return_during_a_dispute_names_the_open_case(world):
    parcel = Parcel(world.record("DISPUTED", route="return"))
    world.move(parcel, "RETURN", world.rider, leg_id="leg-return")
    assert parcel.status == "RETURNING"
    overtaken = made(parcel, events.DisputeOvertakenByReturn)
    assert [(event.case_id, event.reason) for event in overtaken] == [("case-1", "DAMAGED")]


def test_a_disputed_arrival_is_announced_and_extends_only_the_time_held_there(world):
    parcel = Parcel(
        world.record(
            "DISPUTED",
            holder=world.rider,
            pickup_deadline=None,
            dispute=Dispute("EMPTY", "case-1", world.now, "IN_TRANSIT"),
        )
    )
    arrived = world.now + 96 * HOUR
    arrival = Arrival(arrived + 72 * HOUR, capacity_reserved=False)
    world.move(parcel, "TRANSFER", world.point, facts=world.facts(arrival=arrival), now=arrived)
    assert made(parcel, events.ParcelAtPoint) == []
    parcel.resolve_dispute_and_resume("case-1", Resumption(), arrived + HOUR)
    assert parcel.status == "AT_POINT"
    assert parcel.record.pickup_deadline == arrival.pickup_deadline + HOUR
    (announced,) = made(parcel, events.ParcelAtPoint)
    assert announced.location_id == "point-1"
    assert announced.pickup_deadline == parcel.record.pickup_deadline
    assert announced.over_capacity


def test_closures_during_a_dispute_are_not_counted_twice(world):
    parcel = Parcel(world.record("DISPUTED"))
    deadline = parcel.record.pickup_deadline
    later = world.now + 10 * HOUR
    parcel.resolve_dispute_and_resume("case-1", Resumption(4 * HOUR), later)
    assert parcel.record.pickup_deadline == deadline + 6 * HOUR
    due = deadline + 10 * HOUR
    check = ExpiryCheck(4 * HOUR, HOUR)
    refused = due - timedelta(seconds=1)
    with pytest.raises(errors.DeadlineNotReachedError):
        parcel.expire(check, refused)
    parcel.expire(check, due)


def test_resolving_never_shortens_the_deadline(world):
    for resumption, at in (
        (Resumption(), world.now - HOUR),
        (Resumption(5 * HOUR), world.now + HOUR),
    ):
        parcel = Parcel(world.record("DISPUTED"))
        deadline = parcel.record.pickup_deadline
        parcel.resolve_dispute_and_resume("case-1", resumption, at)
        assert parcel.record.pickup_deadline == deadline


def test_a_parcel_that_had_expired_is_still_expired_after_a_dispute(world):
    parcel = Parcel(world.record("EXPIRED"))
    world.move(parcel, "HANDOVER", world.recipient)
    world.move(parcel, "PUT_BACK", world.point)
    world.move(parcel, "TRANSFER", world.hub)
    parcel.attach_case("case-1", world.now)
    parcel.resolve_dispute_and_resume("case-1", Resumption(), world.now)
    assert parcel.status == "EXPIRED"


# Deadlines


def test_expiry_and_extension_count_stored_paused_time(world):
    stored = {"pickup_deadline": world.now, "deadline_paused": 48 * HOUR}
    parcel = Parcel(world.record("AT_POINT", **stored))
    late = world.now + 30 * HOUR
    refuses(
        parcel,
        errors.DeadlineNotReachedError,
        lambda: parcel.expire(ExpiryCheck(timedelta(0), HOUR), late),
    )
    parcel.extend_deadline(HOUR, world.extension(), late)
    assert parcel.record.deadline_paused == 48 * HOUR


def test_an_extension_counts_the_outage_and_has_a_longest_length(world):
    parcel = Parcel(world.record("AT_POINT", pickup_deadline=world.now))
    late = world.now + 30 * HOUR
    refuses(
        parcel,
        errors.ExtensionRefusedError,
        lambda: parcel.extend_deadline(HOUR, world.extension(), late),
    )
    outage = world.extension(paused_for=48 * HOUR, max_length=2 * HOUR)
    refuses(
        parcel,
        errors.ExtensionRefusedError,
        lambda: parcel.extend_deadline(2 * HOUR + timedelta(seconds=1), outage, late),
    )
    parcel.extend_deadline(2 * HOUR, outage, late)
    assert parcel.record.deadline_paused == 48 * HOUR


def test_arriving_starts_a_fresh_deadline_and_leaving_clears_it(world):
    stored = {"deadline_paused": 5 * HOUR, "deadline_extensions": 1}
    for receiver, state in ((world.rider, "IN_TRANSIT"), (world.hub, "AT_HUB")):
        parcel = Parcel(world.record("AT_POINT", **stored))
        world.move(parcel, "TRANSFER", receiver)
        assert (parcel.status, parcel.record.pickup_deadline) == (state, None)
        world.move(parcel, "TRANSFER", world.point)
        assert parcel.record.deadline_paused == timedelta(0)
        assert parcel.record.deadline_extensions == 0


# Legs


def test_closing_a_parcel_leaves_no_open_leg(world, attempts):
    def close(name, state, route="outbound"):
        parcel = Parcel(world.record(state, route=route))
        if name in attempts:
            attempts[name](world, parcel)
        else:
            receiver = world.recipient if name == "HANDOVER" else world.operator
            world.move(parcel, name, receiver)
        return parcel

    for name, state, route in (
        ("cancel", "READY", "outbound"),
        ("recipient_refuse", "READY", "outbound"),
        ("decide_claim_lost", "IN_TRANSIT", "outbound"),
        ("decide_claim_damaged", "EXPIRED", "return"),
        ("dispose", "IN_CUSTODY", "return"),
        ("HANDOVER", "EXPIRED", "return"),
        ("TAKE_CUSTODY", "EXPIRED", "return"),
    ):
        parcel = close(name, state, route)
        assert parcel.record.route.open_legs == (), name
        assert any(isinstance(event, events.LegClosed) for event in parcel.pull_events()), name


def test_the_leg_that_moved_is_reported_whatever_the_event_named(world):
    parcel = world.ready()
    parcel.pull_events()
    world.move(parcel, "COLLECT", world.rider)
    told = parcel.pull_events()
    assert (told[0].leg_id, told[0].names_unknown_leg) == ("leg-collect", False)
    assert (
        events.LegStarted(header=told[0].header, leg_id="leg-collect", rider_id="rider-1") in told
    )

    world.move(parcel, "TRANSFER", world.hub, leg_id="leg-from-nowhere")
    told = parcel.pull_events()
    assert (told[0].leg_id, told[0].names_unknown_leg) == ("leg-collect", True)
    assert [e.leg_id for e in told if isinstance(e, events.LegCompleted)] == ["leg-collect"]


def test_a_takeover_by_another_rider_is_visible(world):
    parcel = world.ready()
    parcel.assign_leg("leg-collect", Carrier("carrier-1", "rider-1"), world.now)
    parcel.pull_events()
    world.move(parcel, "COLLECT", world.other_rider)
    (change,) = made(parcel, events.LegRiderChanged)
    assert (change.leg_id, change.from_rider_id, change.to_rider_id) == (
        "leg-collect",
        "rider-1",
        "rider-2",
    )


def test_reassigning_supersedes_the_leg(world):
    parcel = Parcel(world.record("IN_TRANSIT", world.door_destination, "assigned"))
    newcomer = Carrier("carrier-2", "rider-2")
    refuses(
        parcel,
        errors.InvalidParcelDataError,
        lambda: parcel.reassign_leg("leg-final", newcomer, "leg-new", " ", world.now),
    )
    refuses(
        parcel,
        errors.IllegalLegTransitionError,
        lambda: parcel.reassign_leg("leg-collect", newcomer, "leg-new", "boss-1", world.now),
    )
    parcel.reassign_leg("leg-final", newcomer, "leg-new", "boss-1", world.now)
    old, new = (parcel.record.route.leg(name) for name in ("leg-final", "leg-new"))
    assert (old.status, old.closed_because) == ("SUPERSEDED", "REASSIGNED")
    assert (new.status, new.carrier, new.assigned_by) == ("ASSIGNED", newcomer, "boss-1")
    assert new.stage == old.stage
    assert [event.changed_by for event in made(parcel, events.LegReplaced)] == ["boss-1"]
    refuses(parcel, errors.DeliveryJobNotAcceptedError, lambda: parcel.start_final_leg(world.now))


def test_a_leg_needs_a_carrier(world):
    parcel = Parcel(world.record("READY"))
    refuses(
        parcel,
        errors.InvalidParcelDataError,
        lambda: parcel.assign_leg("leg-final", Carrier(), world.now),
    )


def test_a_leg_named_by_the_event_is_the_one_that_ends_here(world):
    destination = world.point_destination.place
    first = world.leg("leg-a", "LINE_HAUL", Place("SELLER", "seller-1"), destination)
    loop = (first, world.leg("leg-b", "FINAL", destination, destination))
    parcel = world.ready(option=world.option(legs=loop))
    world.move(parcel, "COLLECT", world.point, leg_id="leg-b")
    assert [leg.status for leg in parcel.record.route.legs] == ["SUPERSEDED", "DONE"]


# Refusal and redirect


def test_a_refused_parcel_does_not_go_out_again(world):
    parcel = Parcel(world.record("IN_TRANSIT", world.door_destination, "assigned"))
    parcel.start_final_leg(world.now)
    parcel.refuse("NOT_SAID", world.now)
    parcel.pull_events()
    later = world.now + HOUR
    refuses(parcel, errors.RecipientRefusedError, lambda: parcel.start_final_leg(later))
    stale = RecipientConsent("consent-0", world.now - HOUR)
    refuses(parcel, errors.RecipientRefusedError, lambda: parcel.accept_redelivery(stale, later))
    parcel.accept_redelivery(RecipientConsent("consent-1", later), later)
    assert [e.consent_record_id for e in made(parcel, events.RedeliveryAccepted)] == ["consent-1"]
    refuses(
        parcel,
        errors.GuardRefusedError,
        lambda: parcel.accept_redelivery(RecipientConsent("consent-2", later), later),
    )
    parcel.start_final_leg(later)


def test_a_refusal_is_not_forgotten_when_nobody_opens_the_next_day(world):
    parcel = Parcel(world.record("IN_TRANSIT", world.door_destination, "assigned"))
    parcel.refuse("NOT_SAID", world.now)
    world.visit(parcel, "NOT_ANSWERING", world.now + 24 * HOUR)
    assert parcel.record.door_refusal is not None


@pytest.mark.parametrize(
    ("reason", "paid", "tries", "excused"),
    [
        ("NOT_ANSWERING", False, 1, 0),
        ("CLOSED", True, 1, 0),
        ("UNSAFE", False, 0, 1),
        ("PAYMENT_NOT_ANSWERED", True, 0, 1),
        ("PAYMENT_NOT_ANSWERED", False, 1, 0),
    ],
)
def test_only_what_the_recipient_did_uses_up_a_try(world, reason, paid, tries, excused):
    parcel = Parcel(world.record("IN_TRANSIT", world.door_destination, "assigned"))
    world.visit(parcel, reason, paid_by_word=paid)

    assert (parcel.record.failed_attempts, parcel.record.uncounted_visits) == (tries, excused)
    [event] = made(parcel, events.DeliveryAttemptFailed)
    assert (event.reason, event.uses_up_a_try) == (reason, bool(tries))


def test_one_doorstep_is_one_visit_however_often_it_is_recorded(world):
    parcel = Parcel(world.record("IN_TRANSIT", world.door_destination, "assigned"))
    for minutes in (0, 5, 10, 239):
        world.visit(parcel, "NOT_ANSWERING", world.now + timedelta(minutes=minutes))
    assert parcel.record.failed_attempts == 1
    world.visit(parcel, "NOT_ANSWERING", world.now + 4 * HOUR)
    assert parcel.record.failed_attempts == 2


def test_a_visit_told_late_counts_and_moves_nothing(world):
    parcel = Parcel(world.record("AT_HUB", world.door_destination))
    rules = VisitRules(3, 4 * HOUR)
    late = FailedVisit("CLOSED", world.now - 20 * HOUR)
    parcel.record_late_visit(FailedVisit("NOT_ANSWERING", world.now), rules, world.now)
    parcel.record_late_visit(late, rules, world.now)
    parcel.record_late_visit(replace(late, with_another=True), rules, world.now)

    record = parcel.record
    assert (record.status, record.failed_attempts, record.door_refusal) == ("AT_HUB", 2, None)
    assert record.last_visit_at == world.now


def test_a_try_is_given_back_once_for_each_that_was_used(world):
    parcel = Parcel(world.record("AT_HUB", world.door_destination, failed_attempts=1))
    parcel.give_a_try_back(world.now)
    assert parcel.record.failed_attempts == 0
    assert [event.attempts for event in made(parcel, events.TryGivenBack)] == [0]
    refuses(parcel, errors.GuardRefusedError, lambda: parcel.give_a_try_back(world.now))


def test_nobody_visits_a_door_with_a_parcel_that_goes_elsewhere(world):
    for parcel in (
        Parcel(world.record("IN_TRANSIT", world.point_destination, "assigned")),
        Parcel(world.record("IN_TRANSIT", world.door_destination, "return")),
    ):
        refuses(parcel, errors.GuardRefusedError, lambda p=parcel: world.visit(p, "CLOSED"))


def test_a_door_that_was_never_safe_to_try_needs_our_staff(world):
    parcel = Parcel(world.record("IN_TRANSIT", world.door_destination, uncounted_visits=2))
    refuses(
        parcel,
        errors.ReturnNotAllowedError,
        lambda: parcel.plan_return(world.return_leg(), "NOT_DELIVERABLE", 3, world.now),
    )
    known = ReturnGrounds("IN_TRANSIT", False, False, 0, 3, False, uncounted_visits=3)
    assert known.reason() is None
    assert replace(known, by_our_staff=True).reason() == "NOT_DELIVERABLE"


def test_a_parcel_that_goes_back_does_not_wait_for_its_recipient(world):
    parcel = Parcel(world.record("IN_TRANSIT", route="return"))
    parcel.pull_events()
    world.move(parcel, "TRANSFER", world.point)
    assert parcel.status == "RETURNING"
    assert parcel.record.pickup_deadline is None
    assert made(parcel, events.ParcelAtPoint) == []


def test_a_parcel_left_at_a_shop_near_the_door_can_be_collected_there(world):
    parcel = Parcel(world.record("AT_HUB", world.door_destination, holder=world.hub))
    here = Destination("POINT", location_id=world.hub.id)
    offer = world.redirect_offer(here, start=here.place)
    consent = RecipientConsent("consent-1", world.now)

    parcel.redirect(offer, consent, world.now, world.arrival())

    assert parcel.status == "AT_POINT"
    assert parcel.record.destination == here
    elsewhere = Parcel(world.record("AT_HUB", world.door_destination, holder=world.hub))
    refuses(
        elsewhere,
        errors.IllegalParcelTransitionError,
        lambda: elsewhere.redirect(world.redirect_offer(), consent, world.now, world.arrival()),
    )


def test_a_redirect_clears_the_refusal(world):
    parcel = Parcel(world.record("OUT_FOR_DELIVERY", route="assigned"))
    parcel.refuse("NOT_SAID", world.now)
    other_door = Destination("DOOR", address_id="address-2")
    consent = RecipientConsent("consent-1", world.now)
    stale = RecipientConsent("consent-0", world.now - HOUR)
    parcel.pull_events()
    refuses(
        parcel,
        errors.RecipientRefusedError,
        lambda: parcel.redirect(world.redirect_offer(other_door), stale, world.now),
    )
    parcel.redirect(world.redirect_offer(other_door), consent, world.now)
    assert parcel.record.door_refusal is None


def test_redirecting_to_where_the_parcel_is_does_not_strand_it(world):
    parcel = world.ready()
    shop = Holder("LOCATION", "point-2")
    world.move(parcel, "COLLECT", shop)
    assert parcel.status == "IN_TRANSIT"
    parcel.pull_events()
    offer, consent = world.redirect_offer(), RecipientConsent("consent-1", world.now)
    refuses(parcel, errors.MissingFactError, lambda: parcel.redirect(offer, consent, world.now))
    parcel.redirect(offer, consent, world.now, world.arrival())
    assert (parcel.status, parcel.holder) == ("AT_POINT", shop)
    assert parcel.record.pickup_deadline == world.arrival().pickup_deadline
    assert parcel.record.route.open_legs == ()
    assert len(made(parcel, events.ParcelAtPoint)) == 1


def test_a_new_final_leg_connects_to_the_route(world):
    parcel = collected(world)
    consent = RecipientConsent("consent-1", world.now)
    offer = world.redirect_offer()
    for wrong in (
        replace(offer.final_leg, from_place=Place("LOCATION", "hub-2")),
        replace(offer.final_leg, kind="LINE_HAUL"),
        replace(offer.final_leg, price=world.money(1, "RON")),
    ):
        refuses(
            parcel,
            errors.InvalidParcelDataError,
            lambda w=wrong: parcel.redirect(replace(offer, final_leg=w), consent, world.now),
        )
    with pytest.raises(errors.InvalidParcelDataError):
        replace(offer, destination=world.point_destination)


# Custody guards


def test_custody_rule_is_told_the_fee_is_outstanding(field):
    parcel = field.booked()
    before = parcel.record
    event = field.event("COLLECT", field.seller, field.rider, "h-1", field.now, grant_id="grant-1")
    field.paid = PaymentFacts(False, False, None)
    decision = field.report(parcel, field.device(field.rider), event, field.now, purpose="COLLECT")
    assert (decision.outcome, decision.reason) == ("CONFLICT", "WRONG_STATE")
    assert parcel.record is before


def test_a_handover_names_this_parcels_recipient(world):
    parcel = Parcel(world.record("AT_POINT"))
    stranger = Holder("RECIPIENT", "parcel-2")
    refuses(parcel, errors.WrongPartyError, lambda: world.move(parcel, "HANDOVER", stranger))


@pytest.mark.parametrize(
    ("state", "kind", "movement", "receiver"),
    [
        ("AT_POINT", "TRANSFER", "HANDOVER", "hub"),
        ("EXPIRED", "TRANSFER", "TRANSFER", "compartment"),
        ("RETURNING", "TRANSFER", "RETURN", "hub"),
        ("AT_POINT", "HANDOVER", "TRANSFER", "recipient"),
    ],
)
def test_the_decision_must_be_about_the_event(world, state, kind, movement, receiver):
    parcel = Parcel(world.record(state))
    refuses(
        parcel,
        errors.DecisionMismatchError,
        lambda: world.move(parcel, kind, getattr(world, receiver), movement=movement),
    )


def test_the_releasing_side_cannot_end_its_own_liability(world):
    parcel = collected(world)
    event = world.move(parcel, "TRANSFER", world.hub, flags=("UNCONFIRMED",))
    parcel.pull_events()
    own = replace(CONFIRMS, reported_by="RELEASING")
    refuses(
        parcel,
        errors.DecisionMismatchError,
        lambda: parcel.confirm_handover(ConfirmedPair(event, own), world.now),
    )
    parcel.confirm_handover(ConfirmedPair(event, CONFIRMS), world.now)
    parcel.confirm_handover(ConfirmedPair(event, own), world.now)
    assert parcel.liable_holder == world.hub


def test_liable_holder_is_the_earliest_waiting(world):
    parcel = collected(world)
    first = world.move(parcel, "TRANSFER", world.hub, flags=("UNCONFIRMED",))
    world.move(parcel, "TRANSFER", world.other_rider, flags=("UNCONFIRMED",))
    assert parcel.liable_holder == world.rider
    parcel.confirm_handover(ConfirmedPair(first, CONFIRMS), world.now)
    assert parcel.liable_holder == world.hub


def test_missing_door_events_are_a_refusal(world):
    blind = world.facts(door=None)
    parcel = Parcel(world.record("IN_TRANSIT", world.locker_destination))
    refuses(
        parcel,
        errors.DoorEvidenceError,
        lambda: world.move(parcel, "DEPOSIT", world.compartment, facts=blind),
    )
    given = Parcel(world.record("IN_LOCKER"))
    world.move(given, "HANDOVER", world.recipient)
    given.pull_events()
    refuses(
        given,
        errors.DoorEvidenceError,
        lambda: world.move(given, "PUT_BACK", world.compartment, facts=blind),
    )
    other = world.facts(door=world.door(compartment_id="compartment-2"))
    refuses(
        parcel,
        errors.DecisionMismatchError,
        lambda: world.move(parcel, "DEPOSIT", world.compartment, facts=other),
    )


def test_the_applier_can_ask_what_an_event_needs(world):
    parcel = collected(world)

    def needs(kind, to, subject=parcel):
        return subject.needs_arrival(world.accepted(subject, kind, to).event)

    assert parcel.leg_kind("leg-final") == "FINAL"
    assert parcel.leg_kind("leg-from-nowhere") is None
    assert parcel.leg_kind(None) is None
    assert needs("TRANSFER", world.point)
    assert needs("DEPOSIT", world.compartment)
    assert not needs("TRANSFER", world.hub)
    assert not needs("TRANSFER", world.other_rider)
    assert not needs("HANDOVER", world.recipient)
    assert not needs("TRANSFER", world.compartment)
    expired = Parcel(world.record("EXPIRED", holder=world.hub))
    assert not needs("TRANSFER", world.point, expired)


# Inputs


def test_every_amount_on_a_parcel_is_in_one_currency(world):
    lei = world.money(1, "RON")
    contents = replace(world.booking().contents, declared_value=lei)
    with pytest.raises(errors.InvalidParcelDataError):
        world.booked(contents=contents)
    record = world.record("IN_TRANSIT")
    foreign_leg = replace(record.route.legs[0], price=lei)
    for wrong in (
        {"contents": contents},
        {"expected_on_delivery": lei},
        {"route": replace(record.route, legs=(foreign_leg,))},
        {"price": replace(record.price, platform_fee=lei)},
        {"price": replace(record.price, lines=(replace(record.price.lines[0], amount=lei),))},
    ):
        with pytest.raises(errors.BrokenRecordError):
            Parcel(replace(record, **wrong))


def test_unknown_names_are_refused(world):
    for build in (
        lambda: ApprovedClaim("claim-1", "CANCELLED"),
        lambda: world.booking(booked_via="FAX"),
        lambda: FeeSettlement("GIFT", "ref", world.money(1)),
        lambda: PaymentFacts(True, False, "MAYBE"),
        lambda: Destination("BOAT", location_id="point-1"),
        lambda: Place("BOAT", "place-1"),
    ):
        with pytest.raises(errors.InvalidParcelDataError):
            build()
    waiting = Parcel(world.record("AT_POINT"))
    out = Parcel(world.record("OUT_FOR_DELIVERY"))
    ready = Parcel(world.record("READY"))
    for parcel, action in (
        (waiting, lambda: waiting.open_dispute("case-1", "Achieng", world.now)),
        (waiting, lambda: waiting.open_dispute("case-1", "PUT_BACK", world.now)),
        (out, lambda: world.visit(out, "RAIN")),
        (ready, lambda: ready.cancel("", world.now)),
        (ready, lambda: ready.fail_leg("leg-final", "BORED", "leg-new", world.now)),
    ):
        refuses(parcel, errors.InvalidParcelDataError, action)


def test_blank_ids_and_negative_times_are_refused(world):
    event = world.accepted(collected(world), "TRANSFER", world.hub).event
    accepted = Decision("APPLY", movement="TRANSFER")
    for build in (
        lambda: Place("LOCATION", " "),
        lambda: FeeSettlement("PAYMENT", "", world.money(1)),
        lambda: RecipientConsent("", world.now),
        lambda: AcceptedCustody(event, accepted, "", world.now),
        lambda: ApprovedClaim("", "LOST"),
        lambda: world.option(quote_id=""),
        lambda: DisposalRule("", HOUR),
        lambda: DisposalRule("KE", -HOUR),
        lambda: ExpiryCheck(-HOUR, HOUR),
        lambda: ExpiryCheck(HOUR, -HOUR),
        lambda: Resumption(-HOUR),
        lambda: world.extension(paused_for=-HOUR),
    ):
        with pytest.raises(errors.InvalidParcelDataError):
            build()


def test_every_time_must_carry_its_zone(world, attempts):
    naive = datetime(2030, 3, 4)
    event = world.accepted(collected(world), "TRANSFER", world.hub).event
    accepted = Decision("APPLY", movement="TRANSFER")
    for build in (
        lambda: Arrival(naive, True),
        lambda: world.option(expires_at=naive),
        lambda: RecipientConsent("consent-1", naive),
        lambda: AcceptedCustody(event, accepted, "device-1", naive),
        lambda: ExpiryCheck(HOUR, HOUR, naive),
    ):
        with pytest.raises(errors.NaiveTimeError):
            build()


STATE_FOR = {
    "confirm_fee": "BOOKED",
    "cancel": "READY",
    "recipient_refuse": "READY",
    "correct_recipient_phone": "READY",
    "assign_leg": "READY",
    "reassign_leg": "READY",
    "fail_leg": "READY",
    "start_final_leg": "IN_TRANSIT",
    "accept_redelivery": "IN_TRANSIT",
    "answer_refusal": "IN_TRANSIT",
    "redirect": "IN_TRANSIT",
    "record_failed_attempt": "OUT_FOR_DELIVERY",
    "record_late_visit": "AT_HUB",
    "give_a_try_back": "AT_HUB",
    "refuse": "AT_POINT",
    "open_dispute": "AT_POINT",
    "extend_deadline": "AT_POINT",
    "expire": "AT_POINT",
    "pause_deadline": "AT_POINT",
    "attach_case": "DISPUTED",
    "resolve_dispute": "DISPUTED",
    "resolve_dispute_with_return": "DISPUTED",
    "plan_return": "EXPIRED",
    "dispose": "IN_CUSTODY",
    "decide_claim_lost": "EXPIRED",
    "decide_claim_damaged": "EXPIRED",
}


class NaiveNow:
    """The world with a time-zone-less clock for the command and nothing else."""

    def __init__(self, world):
        self._world = world

    def __getattr__(self, name):
        return datetime(2030, 3, 4) if name == "now" else getattr(self._world, name)


def test_every_command_refuses_a_naive_time(world, attempts):
    assert set(STATE_FOR) == set(attempts)
    for name, state in STATE_FOR.items():
        parcel = Parcel(world.record(state))
        refuses(
            parcel,
            errors.NaiveTimeError,
            lambda n=name, p=parcel: attempts[n](NaiveNow(world), p),
        )
    parcel = collected(world)
    event = world.accepted(parcel, "TRANSFER", world.hub).event
    pair = ConfirmedPair(event, CONFIRMS)
    refuses(
        parcel, errors.NaiveTimeError, lambda: parcel.confirm_handover(pair, NaiveNow(world).now)
    )


def test_payment_refusals_say_what_is_due(world):
    owed = world.money(100)
    for payments, due in (
        (PaymentFacts(False, False, None), "platform fee"),
        (PaymentFacts(True, True, None), "release fee"),
        (PaymentFacts(True, False, "EXPECTED"), "pay on delivery"),
    ):
        with pytest.raises(errors.PaymentOutstandingError, match=due) as refused:
            payments.require_releasable(owed)
        assert refused.value.due == due


# Privacy and storage

SECRETS = ("Achieng", "712345678", "711111111", "achieng@example.org", "secret shoes")


def walk_of_every_command(world, attempts):
    """One parcel per command, each given a name and a phone wherever text can be typed."""
    note = "Achieng 0712345678 asked for secret shoes"
    approval = DualApproval("ops-1", "ops-2", "OTHER", note)
    typed = {
        "cancel": lambda p: p.cancel("OTHER", world.now, note),
        "fail_leg": lambda p: p.fail_leg("leg-final", "OTHER", "leg-new", world.now, note),
        "dispose": lambda p: p.dispose(DisposalRule("KE", timedelta(0)), approval, world.now),
    }
    special = {
        "start_final_leg": {"destination": world.door_destination, "route": "assigned"},
        "record_late_visit": {"destination": world.door_destination},
        "give_a_try_back": {"failed_attempts": 1},
        "answer_refusal": {"door_refusal": DoorRefusal(world.now, "NOT_SAID", in_doubt=True)},
        "reassign_leg": {"route": "assigned"},
        "attach_case": {"dispute": Dispute("PUT_BACK", None, world.now, "AT_POINT")},
    }
    contents = replace(world.booking().contents, description="secret shoes")
    for name, state in STATE_FOR.items():
        if name == "accept_redelivery":
            continue
        parcel = Parcel(replace(world.record(state, **special.get(name, {})), contents=contents))
        typed.get(name, lambda p, n=name: attempts[n](world, p))(parcel)
        yield parcel
    parcel = Parcel(world.record("EXPIRED"))
    world.move(parcel, "TAKE_CUSTODY", world.operator, facts=world.facts(approval=approval))
    yield parcel
    yield world.booked(contents=contents)


def leaves(value):
    if is_dataclass(value):
        for field in fields(value):
            yield from leaves(getattr(value, field.name))
    else:
        yield str(value)


def test_no_event_field_carries_caller_text(world, attempts):
    parcels = list(walk_of_every_command(world, attempts))
    assert len(parcels) == len(STATE_FOR) + 1
    for parcel in parcels:
        told = parcel.pull_events()
        assert told
        for event in told:
            for text in leaves(event):
                assert not any(secret in text for secret in SECRETS), type(event)
        for secret in SECRETS:
            assert secret not in repr(parcel.record)
            assert secret not in repr(told)


def test_typed_notes_stay_on_the_record(world):
    parcel = Parcel(world.record("READY"))
    parcel.cancel("OTHER", world.now, "Achieng asked")
    assert parcel.record.cancellation.note == "Achieng asked"
    parcel = Parcel(world.record("READY"))
    parcel.fail_leg("leg-final", "OTHER", "leg-new", world.now, "Achieng asked")
    assert parcel.record.route.leg("leg-final").failure_note == "Achieng asked"
    parcel = Parcel(world.record("EXPIRED"))
    world.move(parcel, "TAKE_CUSTODY", world.operator)
    assert parcel.record.custody_approval == world.approval
    parcel.dispose(DisposalRule("KE", timedelta(0)), world.approval, world.now)
    assert parcel.record.disposal_approval == world.approval


def test_every_event_is_versioned_and_frozen():
    declared = events.ParcelEvent.__subclasses__()
    for kind in declared:
        assert "schema_version" in {field.name for field in fields(kind)}
        assert kind.__dataclass_params__.frozen
        for field in fields(kind):
            free_text = re.fullmatch("str", str(field.type)) or field.type is str
            if free_text:
                assert field.name.endswith("_id") or field.name in {
                    "tracking_number",
                    "country",
                }, (kind, field.name)


def test_a_stored_parcel_does_not_depend_on_the_quote_it_came_from(world):
    booked = world.booked().record
    capped = replace(booked.price, liability_cap=world.money(5000))
    record = replace(booked, price=capped)
    assert {field.name for field in fields(record.price)} == {
        "quote_id",
        "total",
        "platform_fee",
        "lines",
        "liability_cap",
    }
    assert not any("ChosenOption" in str(field.type) for field in fields(record))
    rebuilt = replace(
        record,
        price=type(record.price)(
            "quote-1",
            world.money(250),
            world.money(50),
            record.price.lines,
            world.money(5000),
        ),
    )
    assert Parcel(rebuilt).record == record


def test_phone_and_email_are_hidden(world):
    assert "@" not in repr(world.booking().recipient)
    assert "7123" not in repr(ConfirmedPhone("+254712345678"))


def test_an_event_of_another_kind_is_not_confused_by_its_leg(world):
    parcel = Parcel(world.record("EXPIRED", route="return"))
    event = CustodyEvent(
        "MANUAL", "parcel-1", "leg-return", world.point, world.rider, "h-1", None, 0
    )
    returned = AcceptedCustody(event, Decision("APPLY", movement="RETURN"), "device-1", world.now)
    parcel.apply_custody(returned, world.facts(), world.now)
    assert parcel.status == "RETURNING"


def test_a_refusal_names_its_own_cause(world):
    dropped_off = world.ready(world.door_destination)
    world.move(dropped_off, "COLLECT", world.hub)
    with pytest.raises(errors.GuardRefusedError, match="no rider holds"):
        dropped_off.start_final_leg(world.now)
    put_back = Parcel(world.record("DELIVERED"))
    world.move(put_back, "PUT_BACK", world.point)
    with pytest.raises(errors.CaseMismatchError, match="no case is attached"):
        put_back.resolve_dispute_and_resume("case-1", Resumption(), world.now)
