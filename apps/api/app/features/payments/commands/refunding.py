from dataclasses import dataclass, field, replace
from datetime import timedelta
from uuid import UUID, uuid4

from app.features.payments.commands import refusals
from app.features.payments.commands.settling import HeldBill, Settling
from app.features.payments.domain.bill import BillStatus
from app.features.payments.domain.errors import (
    NotReturnableYetError,
    PaymentError,
    ReceiptMissingError,
    RefundSettledError,
    RefundTooLargeError,
    SamePersonError,
)
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import (
    Payment,
    PaymentStatus,
    RefundStart,
    has_gone_silent,
)
from app.features.payments.domain.provider import (
    Because,
    PromptAccepted,
    PromptReply,
    ProviderEvent,
    Verdict,
)
from app.features.payments.domain.refund import (
    RefundOrder,
    RefundReason,
    RefundStanding,
    RefundWay,
)
from app.features.payments.domain.terms import PaymentMethod, PaymentSubject, SubjectKind
from app.features.payments.events import REFUND_DUE, REFUNDED
from app.features.payments.policy import PaymentPolicy
from app.features.payments.ports import (
    PRICE,
    Bills,
    Cases,
    ClaimsToPay,
    ParcelStandings,
    Payments,
    ReceivedMoney,
    RefundLimits,
    RefundOrders,
    RefundRequest,
)
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved

A_DAY = timedelta(hours=24)
LATER = timedelta(hours=1)
"""When M-Pesa is asked once more, after it was down."""


@dataclass(frozen=True)
class GiveBackForParcel:
    """Our service failed after the parcel had left."""

    parcel_id: UUID
    money: Money


@dataclass(frozen=True)
class Returned:
    order_id: UUID
    receipt: str = field(repr=False)


class Refunding:
    """Money goes back to whoever sent it, never to a number that somebody names, and never more
    than came. The system returns what was cancelled before it travelled. Anything else a person of
    finance asks for, and above a limit a second one agrees."""

    def __init__(
        self,
        context: RequestContext,
        settling: Settling,
        payments: Payments,
        bills: Bills,
        cases: Cases,
        orders: RefundOrders,
        outbox: Outbox,
        audit: AuditTrail,
        claims: ClaimsToPay,
        *,
        can_send: bool,
    ) -> None:
        self._context = context
        self._settling = settling
        self._payments = payments
        self._bills = bills
        self._cases = cases
        self._orders = orders
        self._outbox = outbox
        self._audit = audit
        self._claims = claims
        self._can_send = can_send

    def for_cancelled(self, parcel_id: UUID) -> RefundOrder | None:
        """None when nothing was paid for it, or when it went back before. A repeat changes
        nothing."""
        bill_id = self._bills.paid_with(parcel_id)
        held = self.hold(bill_id) if bill_id else None
        original = held.find(held.bill.paid_by) if held else None
        line = held.bill.line_of(parcel_id) if held else None
        if held is None or original is None or line is None:
            return None
        key = f"cancelled:{parcel_id}"
        if self._payments.with_key(key) is not None:
            return None
        before = self._orders.for_parcel(parcel_id)
        left = line.money.less(before) if before else line.money
        if left.is_zero():
            return None
        order = RefundOrder(
            uuid4(),
            left,
            RefundReason.CANCELLED,
            self.way(original, left),
            self._context.now(),
            payment_id=original.id,
            parcel_id=parcel_id,
        )
        self.begin(held, original, order, key)
        return order

    def hold(self, bill_id: UUID) -> HeldBill | None:
        return self._settling.hold(PaymentSubject(SubjectKind.FEE_BILL, bill_id))

    def way(self, original: Payment, money: Money) -> RefundWay:
        """The provider takes back a whole payment that it asked for itself. Whether it takes back
        a part of one is not known, so that is for a person."""
        came = original.held_money or original.evidence.confirmed_amount or original.terms.money
        is_whole = money == came and not original.refunds
        prompted = original.terms.method is PaymentMethod.MPESA_STK
        is_easy = self._can_send and prompted and is_whole
        return RefundWay.PROVIDER if is_easy else RefundWay.BY_HAND

    def begin(self, held: HeldBill, original: Payment, order: RefundOrder, key: str) -> None:
        """Raises PaymentError."""
        now = self._context.now()
        start: RefundStart = (
            original.return_held_money(order.id, key, now)
            if original.held_money is not None
            else original.request_refund(order.id, order.money, key, now)
        )
        if start.refund is None:
            raise RefundSettledError("this refund was begun before")
        held.add_refund(start.refund, original)
        self._orders.add(order)
        self.note("refund.begun", order)
        self.send_if_due(order)

    def send_if_due(self, order: RefundOrder) -> None:
        if order.standing is RefundStanding.DUE and order.way is RefundWay.PROVIDER:
            at = order.created_at + LATER if order.follows else None
            subject = Subject("payment", order.id)
            self._outbox.enqueue(REFUND_DUE, {}, subject=subject, available_at=at)

    def begin_sending(self, refund_id: UUID) -> RefundRequest | None:
        """None when it was sent before. Then nobody knows how it ended, and it is not sent
        again."""
        found = self._find(refund_id)
        if found is None:
            return None
        held, refund, order = found
        original = held.find(refund.terms.refund_of)
        receipt = original.evidence.receipt if original else None
        is_ready = order.standing is RefundStanding.DUE and order.way is RefundWay.PROVIDER
        if not is_ready or receipt is None or refund.prompt_sent_at or not refund.is_open:
            return None
        refund.begin_prompt(self._context.now())
        held.saved(refund, ())
        key = refund.terms.idempotency_key
        return RefundRequest(refund.id, key, refund.terms.money, receipt)

    def finish_sending(self, refund_id: UUID, reply: PromptReply) -> None:
        found = self._find(refund_id)
        if found is None:
            return
        held, refund, order = found
        held.saved(refund, refund.note_prompt_reply(reply, self._context.now()).events)
        earlier = (
            self._payments.unmatched(refund.terms.provider, reply.prompt_reference)
            if isinstance(reply, PromptAccepted)
            else ()
        )
        for event in earlier:
            self._hear(held, refund, event)
        self._follow(held, refund, order)

    def result_came(self, event: ProviderEvent) -> bool:
        """False when we know no such request. It is kept: a result can be faster than the
        reply."""
        refund_id = self._payments.with_prompt(event.provider, event.prompt_reference)
        found = self._find(refund_id) if refund_id else None
        self._payments.store_event(found[1].id if found else None, event, None)
        if found is None:
            return False
        held, refund, order = found
        if event.event_id not in refund.seen_event_ids:
            self._hear(held, refund, event)
            self._follow(held, refund, order)
        return True

    def tell(self, order: RefundOrder) -> None:
        """Nobody knows whose the money was that fits no bill. A claim hears that its part is
        paid."""
        if order.claim_id is not None and order.receipt is not None:
            self._claims.paid(order.claim_id, PRICE, order.receipt, self._context.now())
        if order.payment_id is not None:
            self._outbox.enqueue(REFUNDED, {}, subject=Subject("refund_order", order.id))

    def note(self, action: str, order: RefundOrder) -> None:
        facts = {
            "reason": order.reason.value,
            "way": order.way.value,
            "standing": order.standing.value,
            "amount": str(order.money.amount),
            "payment_id": _text(order.payment_id),
            "received_id": _text(order.received_id),
            "parcel_id": _text(order.parcel_id),
        }
        self._audit.record(AuditRecord(action, Subject("refund_order", order.id), facts))

    def _hear(self, held: HeldBill, refund: Payment, event: ProviderEvent) -> None:
        held.saved(refund, refund.apply_refund_result(uuid4(), event).events)
        if event.verdict is Verdict.UNDECIDED:
            self._cases.open(refund.id, FinanceCaseReason.UNRESOLVED, self._context.now())

    def _follow(self, held: HeldBill, refund: Payment, order: RefundOrder) -> None:
        """What the end of the refund means for its order. When the provider was down and nothing
        can have reached it, it is asked once more, later. Otherwise a person returns it."""
        now, receipt = self._context.now(), refund.evidence.receipt
        if order.standing is not RefundStanding.DUE or refund.is_open:
            return
        if refund.status is PaymentStatus.PAID and receipt is not None:
            order.returned(receipt, None, now)
            self._orders.save(order)
            self.note("refund.returned", order)
            self.tell(order)
            return
        order.fail(now)
        self._orders.save(order)
        self.note("refund.refused_by_provider", order)
        original = held.find(refund.terms.refund_of)
        if original is None:
            return
        was_down = refund.failed_because is Because.PROVIDER_DOWN and order.follows is None
        way = RefundWay.PROVIDER if was_down else RefundWay.BY_HAND
        next_one = replace(
            order,
            id=uuid4(),
            way=way,
            created_at=now,
            standing=RefundStanding.DUE,
            follows=order.id,
            ended_at=None,
        )
        self.begin(held, original, next_one, f"{refund.terms.idempotency_key}:{way.value}")

    def _find(self, refund_id: UUID) -> tuple[HeldBill, Payment, RefundOrder] | None:
        held = self._settling.hold(self._payments.subject_of(refund_id))
        refund = held.find(refund_id) if held else None
        order = self._orders.lock(refund_id) if refund else None
        if held is None or refund is None or order is None:
            return None
        return held, refund, order


class RefundDesk:
    """What a person of finance does about refunds."""

    def __init__(
        self,
        context: RequestContext,
        policy: PaymentPolicy,
        refunding: Refunding,
        settling: Settling,
        payments: Payments,
        bills: Bills,
        cases: Cases,
        orders: RefundOrders,
        received: ReceivedMoney,
        parcels: ParcelStandings,
        claims: ClaimsToPay,
        limits: RefundLimits,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._policy = policy
        self._refunding = refunding
        self._settling = settling
        self._payments = payments
        self._bills = bills
        self._cases = cases
        self._orders = orders
        self._received = received
        self._parcels = parcels
        self._claims = claims
        self._limits = limits
        self._uninvolved = uninvolved

    def permit(self) -> None:
        self._policy.settle(self._context.actor)

    def for_case(self, case_id: UUID) -> RefundOrder:
        """All of a payment that is of no use: it came twice, too late, or as another amount."""
        self.permit()
        payment_id = self._cases.payment_of(case_id)
        subject = self._payments.subject_of(payment_id) if payment_id else None
        held = self._held(subject)
        original = held.find(payment_id)
        is_counted = original is not None and held.bill.paid_by == original.id
        if original is None or original.id not in {one.id for one in held.payments} or is_counted:
            raise refusals.nothing_to_give_back()
        money = original.held_money or original.refundable
        if money.is_zero():
            raise refusals.nothing_to_give_back()
        is_double = FinanceCaseReason.PAID_TWICE in original.cases_raised
        reason = RefundReason.PAID_TWICE if is_double else RefundReason.CAME_FOR_NOTHING
        return self._ask(held, original, money, reason, None)

    def for_parcel(self, command: GiveBackForParcel, claim_id: UUID | None = None) -> RefundOrder:
        self.permit()
        bill_id = self._bills.paid_with(command.parcel_id)
        if bill_id is None:
            raise refusals.nothing_to_give_back()
        held = self._held(PaymentSubject(SubjectKind.FEE_BILL, bill_id))
        if self._parcels.waits_to_leave(command.parcel_id):
            raise refusals.cancel_it_first()
        original, line = held.find(held.bill.paid_by), held.bill.line_of(command.parcel_id)
        if original is None or line is None or held.bill.status is not BillStatus.PAID:
            raise refusals.nothing_to_give_back()
        before = self._orders.for_parcel(command.parcel_id)
        left = line.money.less(before) if before else line.money
        if command.money.exceeds(left):
            raise refusals.more_than_is_left(left)
        return self._ask(
            held,
            original,
            command.money,
            RefundReason.SERVICE_FAILED,
            command.parcel_id,
            claim_id,
        )

    def for_claim(self, claim_id: UUID) -> RefundOrder:
        """What the seller paid for a parcel whose claim was decided. Several people agreed to it,
        so there is no limit, and whoever sends it is none of them."""
        self.permit()
        claim = self._claims.payable(claim_id)
        amount = claim.left.get(PRICE) if claim else None
        if claim is None or amount is None:
            raise refusals.nothing_to_pay()
        if self._person() in claim.deciders:
            raise refusals.who_decided_does_not_pay()
        command = GiveBackForParcel(claim.parcel_id, Money(amount, claim.currency))
        return self.for_parcel(command, claim_id)

    def for_received(self, received_id: UUID) -> RefundOrder:
        """Money that fits no bill. Only what the provider's own list has: a callback can be made
        up, and then somebody would be paid who never paid us."""
        self.permit()
        money = self._received.lock(received_id)
        if money is None:
            raise refusals.not_found()
        is_taken = money.payment_id is not None or money.ended_at is not None
        if is_taken or self._orders.is_returning(received_id):
            raise refusals.has_an_owner()
        if money.listed_at is None:
            raise refusals.not_listed_yet()
        order = RefundOrder(
            uuid4(),
            money.money,
            RefundReason.FITS_NO_BILL,
            RefundWay.BY_HAND,
            self._context.now(),
            received_id=received_id,
            asked_by=self._context.actor.id,
        )
        self._check_limit(order)
        self._orders.add(order)
        self._refunding.note("refund.begun", order)
        return order

    def approve(self, order_id: UUID) -> None:
        _, order = self._of_order(order_id)
        try:
            order.approve(self._person(), self._context.now())
        except SamePersonError:
            raise refusals.somebody_else_agrees() from None
        except RefundSettledError:
            raise refusals.already_settled() from None
        self._orders.save(order)
        self._refunding.note("refund.approved", order)
        self._refunding.send_if_due(order)

    def decline(self, order_id: UUID) -> None:
        held, order = self._of_order(order_id)
        now = self._context.now()
        try:
            order.decline(self._person(), now)
        except RefundSettledError:
            raise refusals.already_settled() from None
        self._orders.save(order)
        refund = held.find(order.id) if held else None
        if held is not None and refund is not None:
            held.saved(refund, refund.withdraw_refund(now).events)
        self._refunding.note("refund.declined", order)

    def returned(self, command: Returned) -> None:
        """Somebody returned it in the provider's portal. Also for a refund that the provider took
        and never answered: the portal shows what became of it."""
        held, order = self._of_order(command.order_id)
        now, refund = self._context.now(), held.find(order.id) if held else None
        is_silent = refund is not None and has_gone_silent(refund, now)
        is_sent = order.standing is RefundStanding.DUE and order.way is RefundWay.PROVIDER
        if is_sent and not is_silent:
            raise refusals.provider_returns_it()
        if self._orders.is_receipt_known(command.receipt):
            raise refusals.receipt_of_something_else()
        try:
            order.returned(command.receipt, self._person(), now)
        except NotReturnableYetError:
            raise refusals.second_person_first() from None
        except RefundSettledError:
            raise refusals.already_settled() from None
        self._orders.save(order)
        if held is not None and refund is not None:
            held.saved(refund, refund.note_returned_by_hand(command.receipt, now).events)
        if order.received_id is not None:
            self._received.end(order.received_id, None, self._person())
        self._refunding.note("refund.returned", order)
        self._refunding.tell(order)

    def _ask(
        self,
        held: HeldBill,
        original: Payment,
        money: Money,
        reason: RefundReason,
        parcel_id: UUID | None,
        claim_id: UUID | None = None,
    ) -> RefundOrder:
        order = RefundOrder(
            uuid4(),
            money,
            reason,
            self._refunding.way(original, money),
            self._context.now(),
            payment_id=original.id,
            parcel_id=parcel_id,
            claim_id=claim_id,
            asked_by=self._person(),
        )
        if claim_id is None:
            self._check_limit(order)
        try:
            self._refunding.begin(held, original, order, f"refund:{order.id}")
        except ReceiptMissingError:
            raise refusals.receipt_not_known() from None
        except RefundTooLargeError:
            raise refusals.more_than_is_left(original.refundable) from None
        except PaymentError:
            raise refusals.nothing_to_give_back() from None
        return order

    def _check_limit(self, order: RefundOrder) -> None:
        """Counts what went back of the same money before, so that nobody splits it, and what this
        person gave back in a day, so that nobody does it many times."""
        now = self._context.now()
        of_it = self._orders.alone(order.payment_id, order.received_id)
        in_a_day = self._orders.alone_since(self._person(), now - A_DAY)
        if _with(order.money, of_it).amount > self._limits.alone_up_to(now) or _with(
            order.money, in_a_day
        ).amount > self._limits.alone_in_a_day(now):
            order.ask_a_second_person()

    def _of_order(self, order_id: UUID) -> tuple[HeldBill | None, RefundOrder]:
        """The bill is locked before the order, like everywhere."""
        self.permit()
        subject = self._payments.subject_of(order_id)
        held = self._held(subject) if subject else None
        order = self._orders.lock(order_id)
        if order is None:
            raise refusals.not_found()
        return held, order

    def _held(self, subject: PaymentSubject | None) -> HeldBill:
        held = self._settling.hold(subject)
        if held is None:
            raise refusals.not_found()
        self._uninvolved.require(Subject("fee_bill", held.bill.id), self._context.actor.id)
        return held

    def _person(self) -> UUID:
        person = self._context.actor.id
        if person is None:
            raise refusals.not_found()
        return person


def _with(money: Money, before: Money | None) -> Money:
    return money.plus(before) if before else money


def _text(value: UUID | None) -> str | None:
    return str(value) if value else None
