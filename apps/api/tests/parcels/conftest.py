from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import count

import pytest

from app.features.parcels.domain.facts import (
    AcceptedCustody,
    ApprovedClaim,
    Arrival,
    ConfirmedPair,
    CustodyFacts,
    DisposalRule,
    DoorReport,
    DualApproval,
    ExpiryCheck,
    ExtensionTerms,
    FailedVisit,
    FeeSettlement,
    PaymentFacts,
    RecipientConsent,
    RedirectOffer,
    Resumption,
    VisitRules,
)
from app.features.parcels.domain.legs import Carrier, Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Booking, Parcel
from app.features.parcels.domain.quote import ChosenOption, LegPlan, PriceLine, RuleVersion
from app.features.parcels.domain.record import DeliveryRecord, Dispute
from app.features.parcels.domain.refused_goods import CURRENT_LIST, RefusedGoodsAnswer
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Destination,
    Place,
    RecipientSnapshot,
    TrackingNumber,
    parcel_size,
)
from easylocker_rules import (
    AppliedHandover,
    CustodyContext,
    CustodyEvent,
    CustodySettings,
    Decision,
    Device,
    Grant,
    Holder,
    Receipt,
    effective_time_ms,
    judge_event,
)

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


def ms(moment):
    return (moment - EPOCH) // timedelta(milliseconds=1)


class World:
    """Builds parcels, facts and decisions. Every value is fixed; nothing reads a clock."""

    now = datetime(2030, 3, 4, 8, 0, tzinfo=timezone.utc)
    seller = Holder("SELLER", "seller-1")
    rider = Holder("RIDER", "rider-1")
    other_rider = Holder("RIDER", "rider-2")
    hub = Holder("LOCATION", "hub-1")
    point = Holder("LOCATION", "point-1")
    compartment = Holder("COMPARTMENT", "compartment-1")
    recipient = Holder("RECIPIENT", "parcel-1")
    operator = Holder("OPERATOR", "operator-1")

    holders = (
        seller,
        rider,
        other_rider,
        hub,
        point,
        Holder("LOCATION", "point-2"),
        compartment,
        recipient,
        operator,
    )

    door_destination = Destination("DOOR", address_id="address-1")
    point_destination = Destination("POINT", location_id="point-1")
    locker_destination = Destination("LOCKER", location_id="locker-1")

    paid = PaymentFacts(True, False, None)
    approval = DualApproval("ops-1", "ops-2", "SELLER_UNREACHABLE", "Achieng asked")
    size = parcel_size(300, 200, 100, 1500)
    limit = parcel_size(600, 400, 400, 20000)

    def __init__(self):
        self._ids = count(1)

    def new_id(self, prefix):
        return f"{prefix}-n{next(self._ids)}"

    def money(self, amount, currency="KES"):
        return Money(Decimal(amount), currency)

    def arrival(self, **changes):
        return replace(Arrival(self.now + 72 * HOUR, True), **changes)

    def door(self, **changes):
        report = DoorReport("locker-1", "compartment-1", True, True, True, True)
        return replace(report, **changes)

    def facts(self, **changes):
        return replace(
            CustodyFacts(self.paid, self.arrival(), self.door(), self.approval), **changes
        )

    def leg(self, leg_id, kind, from_place, to_place):
        return LegPlan(leg_id, kind, from_place, to_place, self.money(100), "carrier-1")

    def return_leg(self, leg_id="leg-return"):
        home = Place("SELLER", "seller-1")
        return self.leg(leg_id, "RETURN", Place("LOCATION", "hub-1"), home)

    def option(self, destination=None, *, direct=False, **changes):
        destination = destination or self.point_destination
        home, hub = Place("SELLER", "seller-1"), Place("LOCATION", "hub-1")
        legs = (
            (self.leg("leg-final", "FINAL", home, destination.place),)
            if direct
            else (
                self.leg("leg-collect", "COLLECT", home, hub),
                self.leg("leg-final", "FINAL", hub, destination.place),
            )
        )
        rule = RuleVersion("rule-1", 3)
        chosen = ChosenOption(
            quote_id="quote-1",
            service="NEXT_DAY",
            destination=destination,
            size_limit=self.limit,
            expires_at=self.now + HOUR,
            total=self.money(250),
            platform_fee=self.money(50),
            price_lines=(
                PriceLine("carriage", self.money(200), "carrier-1", rule),
                PriceLine("platform", self.money(50), "operator-1", rule),
            ),
            legs=legs,
        )
        return replace(chosen, **changes)

    def booking(self, destination=None, *, direct=False, **changes):
        booking = Booking(
            parcel_id="parcel-1",
            tracking_number=TrackingNumber.generate(lambda _: 4),
            seller_organisation_id="seller-1",
            booked_via="PORTAL",
            recipient=RecipientSnapshot(
                "Achieng",
                ConfirmedPhone.from_entries("0712345678", "+254712345678", "KE"),
                "achieng@example.org",
            ),
            size=self.size,
            contents=DeclaredContents.declare(
                "shoes",
                self.money(3000),
                accepts_prohibited_items_rule=True,
                refused_goods=RefusedGoodsAnswer.of(CURRENT_LIST, []),
                now=self.now,
            ),
            option=self.option(destination, direct=direct),
            expected_on_delivery=self.money(0),
        )
        return replace(booking, **changes)

    def booked(self, destination=None, **changes):
        return Parcel.book(self.booking(destination, **changes), self.now)

    def next_start(self, parcel):
        """Where a new final leg has to begin."""
        before = [leg for leg in parcel.record.route.open_legs if leg.kind != "FINAL"]
        if before:
            return before[-1].to_place
        held = parcel.holder
        return Place("LOCATION", held.id if held.kind == "LOCATION" else "hub-1")

    def final_leg(self, parcel):
        end = parcel.record.destination.place
        return self.leg(self.new_id("leg"), "FINAL", self.next_start(parcel), end)

    def resumption(self, parcel, **changes):
        dispute, legs = parcel.record.dispute, parcel.record.route.open_legs
        stranded = dispute and dispute.resume_status in ("IN_TRANSIT", "AT_HUB") and not legs
        leg = self.final_leg(parcel) if stranded else None
        return replace(Resumption(final_leg=leg), **changes)

    def extension(self, **changes):
        return replace(ExtensionTerms(1000, 48 * HOUR, True, timedelta(0)), **changes)

    def redirect_offer(self, destination=None, start=None, **changes):
        destination = destination or Destination("POINT", location_id="point-2")
        start = start or Place("LOCATION", "hub-1")
        leg = self.leg(self.new_id("leg"), "FINAL", start, destination.place)
        return replace(RedirectOffer(destination, leg, self.limit, True), **changes)

    def settlement(self, amount=50):
        return FeeSettlement("PAYMENT", "payment-1", self.money(amount))

    def ready(self, destination=None, **changes):
        parcel = self.booked(destination, **changes)
        parcel.confirm_fee(self.settlement(), self.now)
        return parcel

    def record(self, status, destination=None, route="outbound", **changes):
        """A stored parcel in any state, as a repository would load it."""
        usual = {"IN_LOCKER": self.locker_destination, "OUT_FOR_DELIVERY": self.door_destination}
        base = self.booked(destination or usual.get(status)).record
        holder = {
            **dict.fromkeys(("BOOKED", "READY", "CANCELLED", "RETURNED"), self.seller),
            **dict.fromkeys(("IN_TRANSIT", "OUT_FOR_DELIVERY", "RETURNING"), self.rider),
            **dict.fromkeys(("LOST", "DAMAGED", "SEIZED"), self.rider),
            **dict.fromkeys(("AT_POINT", "DISPUTED", "EXPIRED"), self.point),
            **dict.fromkeys(("IN_CUSTODY", "DISPOSED"), self.operator),
            "AT_HUB": self.hub,
            "IN_LOCKER": self.compartment,
            "DELIVERED": self.recipient,
        }[status]
        routes = {
            "outbound": lambda: base.route,
            "assigned": lambda: (
                base.route.picked_up("rider-1", None, self.now)
                .reached(Place("LOCATION", "hub-1"), None, self.now)
                .assign("leg-final", Carrier("carrier-1", "rider-1"))
            ),
            "return": lambda: base.route.sent_back(self.return_leg()),
            "none": lambda: Route(()),
        }
        at_point = DeliveryRecord("device-point", self.point, self.now, "AT_POINT")
        damaged = Dispute("DAMAGED", "case-1", self.now, "AT_POINT")
        stored = {
            "status": status,
            "holder": holder,
            "route": routes[route](),
            "pickup_deadline": self.now + 72 * HOUR,
            "delivery": at_point if status == "DELIVERED" else None,
            "dispute": damaged if status == "DISPUTED" else None,
            "in_custody_since": self.now if status == "IN_CUSTODY" else None,
        }
        return replace(base, **{**stored, **changes})

    def accepted(self, parcel, kind, to, *, flags=(), leg_id=None, at=None, **event):
        return AcceptedCustody(
            CustodyEvent(
                kind=event.get("event_kind", kind),
                parcel_id=event.get("parcel_id", parcel.id),
                leg_id=leg_id,
                from_holder=event.get("from_holder", parcel.holder),
                to_holder=to,
                handover_id=event.get("handover_id") or self.new_id("handover"),
                grant_id=None,
                occurred_at_ms=ms(at or self.now),
            ),
            Decision("APPLY", flags=flags, movement=event.get("movement", kind)),
            event.get("device_id", "device-1"),
            at or self.now,
        )

    def visit(self, parcel, reason, at=None, **said):
        """A rider at the door, by the rules in force."""
        visit = FailedVisit(reason, at or self.now, **said)
        parcel.record_failed_attempt(visit, VisitRules(3, timedelta(hours=4)), at or self.now)

    def move(self, parcel, kind, to, *, facts=None, now=None, **event):
        accepted = self.accepted(parcel, kind, to, **event)
        parcel.apply_custody(accepted, facts or self.facts(), now or self.now)
        return accepted.event


class Field(World):
    """Replays device events: the shared rule judges, the aggregate applies."""

    settings = CustodySettings(ms(EPOCH + HOUR / 12), ms(EPOCH + HOUR), ms(EPOCH + 48 * HOUR))

    def __init__(self):
        super().__init__()
        self.applied = {}
        self.consumed = {}
        self.sequences = {}
        self.effective = {}

    def device(self, holder, name=None, **changes):
        speaks = {
            "RIDER": {"rider_id": holder.id},
            "LOCATION": {"location_id": holder.id},
            "COMPARTMENT": {"compartment_ids": frozenset({holder.id})},
            "OPERATOR": {"is_operations": True},
        }[holder.kind]
        return replace(Device(name or f"device-{holder.id}", "ACTIVE", **speaks), **changes)

    def report(self, parcel, device, event, received_at, *, leg_kind=None, purpose=None, **extra):
        sequence = extra.get("sequence") or self.sequences.get(device.id, 0) + 1
        self.sequences[device.id] = sequence
        receipt = Receipt(
            sequence, True, True, "NEW", ms(received_at), self.effective.get(device.id)
        )
        effective_ms = effective_time_ms(event.occurred_at_ms, receipt, self.settings.clock_skew_ms)
        self.effective[device.id] = effective_ms
        decision = judge_event(
            event,
            receipt,
            CustodyContext(
                device=device,
                parcel=parcel.for_custody_rule(self.paid),
                leg_kind=leg_kind,
                grant=self._grant(event, purpose),
                paper_code_valid=extra.get("paper", False),
                applied_handover=self.applied.get(event.handover_id),
                settings=self.settings,
            ),
        )
        if decision.outcome == "APPLY":
            effective_at = EPOCH + timedelta(milliseconds=effective_ms)
            accepted = AcceptedCustody(event, decision, device.id, effective_at)
            parcel.apply_custody(accepted, self.facts(), received_at)
            self.applied[event.handover_id] = AppliedHandover(
                event.kind,
                event.handover_id,
                parcel.id,
                device.id,
                decision.reported_by,
                event.from_holder,
                event.to_holder,
            )
            if event.grant_id:
                self.consumed[event.grant_id] = event.handover_id
        elif "CONFIRMS_PAIR" in decision.flags:
            parcel.confirm_handover(ConfirmedPair(event, decision), received_at)
        return decision

    def _grant(self, event, purpose):
        if event.grant_id is None:
            return None
        return Grant(
            event.grant_id,
            event.parcel_id,
            None,
            purpose,
            ms(self.now - 24 * HOUR),
            ms(self.now + 72 * HOUR),
            ms(EPOCH + 72 * HOUR),
            consumed=event.grant_id in self.consumed,
            consumed_handover_id=self.consumed.get(event.grant_id),
        )

    def event(self, kind, from_holder, to_holder, handover_id, at, **changes):
        event = CustodyEvent(kind, "parcel-1", None, from_holder, to_holder, handover_id, None, 0)
        return replace(event, occurred_at_ms=ms(at), **changes)


ATTEMPTS = {
    "confirm_fee": lambda w, p: p.confirm_fee(w.settlement(), w.now),
    "cancel": lambda w, p: p.cancel("CHANGED_MIND", w.now),
    "recipient_refuse": lambda w, p: p.recipient_refuse(w.now),
    "reassign_leg": lambda w, p: p.reassign_leg(
        "leg-final", Carrier("carrier-2", "rider-2"), w.new_id("leg"), "dispatcher-1", w.now
    ),
    "accept_redelivery": lambda w, p: p.accept_redelivery(RecipientConsent("c-2", w.now), w.now),
    "attach_case": lambda w, p: p.attach_case("case-1", w.now),
    "correct_recipient_phone": lambda w, p: p.correct_recipient_phone(
        ConfirmedPhone("+254711111111"), w.now
    ),
    "assign_leg": lambda w, p: p.assign_leg(
        next(iter(p.record.route.open_legs), p.record.route.legs[0]).id,
        Carrier("carrier-1", "rider-1"),
        w.now,
    ),
    "fail_leg": lambda w, p: p.fail_leg(
        next(iter(p.record.route.open_legs), p.record.route.legs[0]).id,
        "BREAKDOWN",
        w.new_id("leg"),
        w.now,
    ),
    "start_final_leg": lambda w, p: p.start_final_leg(w.now),
    "record_failed_attempt": lambda w, p: p.record_failed_attempt(
        FailedVisit("NOT_FOUND", w.now), VisitRules(3, HOUR), w.now
    ),
    "record_late_visit": lambda w, p: p.record_late_visit(
        FailedVisit("NOT_FOUND", w.now), VisitRules(3, HOUR), w.now
    ),
    "give_a_try_back": lambda w, p: p.give_a_try_back(w.now),
    "refuse": lambda w, p: p.refuse(
        "NOT_ORDERED",
        w.now,
        by_an_earlier_rider=p.status == "AT_HUB",
        by_recipient=p.status == "EXPIRED",
    ),
    "answer_refusal": lambda w, p: p.uphold_refusal(w.now),
    "redirect": lambda w, p: p.redirect(
        w.redirect_offer(start=w.next_start(p)),
        RecipientConsent("c-1", w.now),
        w.now,
        w.arrival(),
    ),
    "open_dispute": lambda w, p: p.open_dispute("case-1", "EMPTY", w.now),
    "resolve_dispute": lambda w, p: p.resolve_dispute_and_resume("case-1", w.resumption(p), w.now),
    "resolve_dispute_with_return": lambda w, p: p.resolve_dispute_with_return(
        "case-1", w.return_leg(w.new_id("leg")), w.now
    ),
    "expire": lambda w, p: p.expire(ExpiryCheck(timedelta(0), HOUR), w.now + timedelta(days=400)),
    "extend_deadline": lambda w, p: p.extend_deadline(24 * HOUR, w.extension(), w.now),
    "pause_deadline": lambda w, p: p.pause_deadline(w.now),
    "plan_return": lambda w, p: p.plan_return(
        w.return_leg(w.new_id("leg")),
        {
            "EXPIRED": "UNCLAIMED",
            "RETURNING": "REPLANNED",
            "IN_CUSTODY": "RECLAIMED_BY_SELLER",
        }.get(p.status, "ATTEMPTS_EXHAUSTED"),
        1,
        w.now,
    ),
    "dispose": lambda w, p: p.dispose(DisposalRule("KE", timedelta(0)), w.approval, w.now),
    "decide_claim_lost": lambda w, p: p.decide_claim(ApprovedClaim("claim-1", "LOST"), w.now),
    "decide_claim_damaged": lambda w, p: p.decide_claim(ApprovedClaim("claim-1", "DAMAGED"), w.now),
}


@pytest.fixture
def world():
    return World()


@pytest.fixture
def attempts():
    return ATTEMPTS


@pytest.fixture
def field():
    return Field()
