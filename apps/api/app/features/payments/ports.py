from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from app.features.payments.domain.bill import BillPart, FeeBill, TakenAs
from app.features.payments.domain.events import FinanceCaseReason
from app.features.payments.domain.matching import OpenDifference
from app.features.payments.domain.money import Money
from app.features.payments.domain.payment import Payment
from app.features.payments.domain.payout import PayoutNumber, PayoutOrder
from app.features.payments.domain.portal import PortalLine, PortalStatement
from app.features.payments.domain.provider import (
    PromptReply,
    ProviderEvent,
    QueryAsked,
    StatusAnswer,
)
from app.features.payments.domain.query_budget import QueryBudget
from app.features.payments.domain.refund import RefundOrder
from app.features.payments.domain.terms import Direction, PaymentMethod, PaymentSubject
from app.shared.scope import Scope


@dataclass(frozen=True)
class PromptRequest:
    payment_id: UUID
    idempotency_key: str
    money: Money
    method: PaymentMethod
    payer_phone: str | None = field(repr=False)
    account_reference: str | None = None


@dataclass(frozen=True)
class RefundRequest:
    """Goes to whoever sent the money: the receipt says who, and we do not."""

    payment_id: UUID
    idempotency_key: str
    money: Money
    original_receipt: str = field(repr=False)


@dataclass(frozen=True)
class PayoutRequest:
    """Goes to a number that the seller gave. It cannot be taken back. `reference` is ours, and the
    provider refuses a second request with the same one."""

    payment_id: UUID
    reference: str
    money: Money
    phone: str = field(repr=False)


@dataclass(frozen=True)
class StatusQuery:
    """Enough for an adapter to choose the provider call that can answer.

    The reference is missing when the provider never answered our request or the payer started the
    payment. The receipt is missing until a callback or an answer brought one.
    """

    query_id: UUID
    payment_id: UUID
    idempotency_key: str
    direction: Direction
    method: PaymentMethod
    prompt_reference: str | None
    receipt: str | None = field(repr=False)
    account_reference: str | None = None
    money: Money | None = None
    begun_at: datetime | None = None
    not_receipts: frozenset[str] = field(default=frozenset(), repr=False)
    """Of other payments with the same account reference."""


class PaymentGateway(Protocol):
    """How money comes in and goes out. Expected trouble is an answer, not an exception.

    The provider does not remove duplicates: every request may reach the payer again. Send each
    payment's request once, after `Payment.begin_prompt` is committed.

    A request without a certain reply is PromptUnanswered. PromptRefused is only for a reply that
    proves nothing was sent. A query that fails, times out or brings a code nobody listed is
    UNDECIDED. A provider that answers later returns QueryAsked, and its result becomes a
    StatusAnswer only when it carries the id of a query we sent and came from an allowed source.
    """

    def request_prompt(self, request: PromptRequest) -> PromptReply: ...

    @property
    def can_refund(self) -> bool:
        """Whether it returns a whole payment without a person."""

    def request_refund(self, request: RefundRequest) -> PromptReply: ...

    def can_pay_out(self, money: Money) -> bool:
        """Never rounds: what it cannot send exactly, a person sends."""

    def request_payout(self, request: PayoutRequest) -> PromptReply: ...

    def query_status(self, query: StatusQuery) -> StatusAnswer | QueryAsked: ...


@dataclass(frozen=True)
class Transfer:
    """Money that somebody sent to our PayBill by themselves, as a callback tells it. `typed` is
    what they gave as the account, which can be anything, their own phone number too."""

    provider: str
    receipt: str = field(repr=False)
    money: Money
    typed: str = field(repr=False)
    received_at: datetime


@dataclass(frozen=True)
class Listed:
    """One line of the provider's own list of money that came in. We fetched it ourselves, so it is
    true. `happened_at` is the provider's time, when it can be read."""

    provider: str
    receipt: str = field(repr=False)
    money: Money
    typed: str = field(repr=False)
    happened_at: datetime | None = None


class ListUnavailable(Exception):
    """The list could not be read to its end, which says nothing about what is in it."""


@dataclass(frozen=True)
class RefundNotice:
    """For the seller. It is also how a wrong refund is noticed. `parcel_ends_in` has the last five
    digits of each parcel it was for, and `phone_ends_in` two, or nothing for a payment by hand."""

    refund_id: UUID
    seller_id: UUID
    amount: Decimal
    currency: str
    parcel_ends_in: tuple[str, ...]
    phone_ends_in: str | None
    returned_at: datetime


class SellerMoneyNotices(Protocol):
    def refunded(self, notice: RefundNotice, *, message_id: UUID, timeout: timedelta) -> None: ...


class UnreadableReport(Exception):
    """A callback that is not in the form the provider documents."""


class PaymentProvider(PaymentGateway, Protocol):
    """A gateway that also calls us. Its callbacks are unsigned: they are hints."""

    @property
    def name(self) -> str: ...

    def received_since(self, moment: datetime) -> Sequence[Listed]:
        """Everything that came in since then, as far back as the provider's list reaches. Raises
        ListUnavailable."""

    def read_prompt_report(self, body: bytes) -> ProviderEvent:
        """Raises UnreadableReport."""

    def read_refund_report(self, body: bytes) -> ProviderEvent:
        """Raises UnreadableReport."""

    def read_payout_report(self, body: bytes) -> ProviderEvent:
        """Raises UnreadableReport."""

    def read_transfer_report(self, body: bytes) -> Transfer:
        """Raises UnreadableReport."""


class Payments(Protocol):
    """Remembers the version of each payment it loaded, and refuses to save over a newer one."""

    def add(
        self, payment: Payment, seller_id: UUID, *, returns_held_money: bool = False
    ) -> None: ...

    def save(self, payment: Payment) -> None: ...

    def subject_of(self, payment_id: UUID) -> PaymentSubject | None:
        """Takes no lock. Lock the subject first, then load the payment."""

    def with_prompt(self, provider: str, reference: str) -> UUID | None: ...

    def with_key(self, idempotency_key: str) -> UUID | None: ...

    def lock(self, payment_id: UUID) -> Payment | None: ...

    def of(self, subject: PaymentSubject) -> Sequence[Payment]:
        """All of them, locked, the oldest first."""

    def store_event(self, payment_id: UUID | None, event: ProviderEvent, typed: str | None) -> None:
        """Kept for good. A repeat changes nothing."""

    def unmatched(self, provider: str, prompt_reference: str) -> Sequence[ProviderEvent]:
        """What was heard about a prompt before we knew its reference."""

    def recent_queries(self, provider: str, since: datetime) -> Sequence[datetime]:
        """Locked for the provider until the transaction ends, so that the budget holds."""


@dataclass
class Received:
    """Money that came in, by its receipt. It belongs to a payment, or a person of finance finds
    out whose it is. `listed_at` is empty as long as only a callback told us, which anybody could
    have made up."""

    id: UUID
    provider: str
    receipt: str = field(repr=False)
    money: Money
    typed: str = field(repr=False)
    payment_id: UUID | None
    listed_at: datetime | None
    ended_at: datetime | None


class ReceivedMoney(Protocol):
    def reported(self, transfer: Transfer) -> None:
        """A repeat changes nothing."""

    def placed(self, provider: str, receipt: str, payment_id: UUID) -> None:
        """What a callback told belongs to this payment, unless the list says otherwise."""

    def listed(self, lines: Sequence[Listed]) -> int:
        """Returns how many we had not heard of."""

    def to_place(self, limit: int) -> Sequence[UUID]:
        """Listed, and nobody has looked yet whether it belongs to a payment."""

    def lock(self, received_id: UUID) -> Received | None: ...

    def looked_at(self, received_id: UUID, payment_id: UUID | None) -> None: ...

    def end(self, received_id: UUID, payment_id: UUID | None, person_id: UUID | None) -> None:
        """A person found out whose it is."""

    def belongs_to(self, provider: str, receipt: str, typed: str) -> UUID | None:
        """The payment that this receipt was confirmed for, or that a callback named it for and
        whose account the payer typed."""


@dataclass(frozen=True)
class Sweep:
    id: UUID
    since: datetime


class Sweeps(Protocol):
    """How far we know the provider's list. A gap in it can hide money."""

    def begin(self, provider: str, now: datetime) -> Sweep | None:
        """None when the last one is recent or still at work."""

    def finish(self, sweep_id: UUID, lines: int, new: int, now: datetime) -> None: ...

    def fail(self, sweep_id: UUID, now: datetime) -> None: ...


class Bills(Protocol):
    def hold_seller(self, seller_id: UUID) -> None:
        """Until the transaction ends nobody else makes a bill for this seller."""

    def add(self, bill: FeeBill) -> bool:
        """False when the reference is taken."""

    def save(self, bill: FeeBill) -> None: ...

    def lock(self, bill_id: UUID, scope: Scope) -> FeeBill | None: ...

    def with_reference(self, reference: str) -> UUID | None: ...

    def open_with(self, parcel_ids: Collection[UUID]) -> Sequence[FeeBill]:
        """Open bills that hold any of these parcels, locked."""

    def paid_with(self, parcel_id: UUID) -> UUID | None:
        """The bill that this parcel was paid on."""

    def are_free(self, bill: FeeBill) -> bool:
        """Whether no other bill holds a parcel of this one."""


@dataclass(frozen=True)
class DueFee:
    """What a seller has to pay before we carry a parcel."""

    parcel_id: UUID
    money: Money
    parts: tuple[BillPart, ...]


class CarriageTerms(Protocol):
    """Reads the contracts with those who carry and keep parcels for us."""

    def taken_as(self, payee_id: UUID, label: str, at: datetime) -> TakenAs: ...


class FeesDue(Protocol):
    def among(self, seller_id: UUID, parcel_ids: Collection[UUID]) -> Sequence[DueFee]:
        """Only those that still wait for it. Any other is left out."""


class Cases(Protocol):
    def open(self, payment_id: UUID, reason: FinanceCaseReason, now: datetime) -> None:
        """For finance, with a last day. A repeat changes nothing."""

    def payment_of(self, case_id: UUID) -> UUID | None:
        """Of a case that is still open."""

    def close(
        self, payment_id: UUID, reasons: Collection[FinanceCaseReason], now: datetime
    ) -> None:
        """Nobody has to look any more, because the provider answered after all."""


class PortalStatements(Protocol):
    def hold(self, provider: str) -> None: ...

    def with_digest(self, provider: str, digest: str) -> UUID | None:
        """The same file, read before."""

    def contradicts(self, provider: str, lines: Sequence[PortalLine]) -> bool:
        """Whether an earlier file said something else about one of these."""

    def add(
        self,
        statement_id: UUID,
        provider: str,
        first: date,
        digest: str,
        statement: PortalStatement,
        by: UUID | None,
    ) -> None: ...


class Matches(Protocol):
    def next_day(self, provider: str, now: datetime) -> tuple[date, bool] | None:
        """The oldest day that is over, was not matched, and whose lines are all there. After two
        days it is matched all the same, and the second value is false. None when nothing is due."""

    def match(self, provider: str, day: date, *, is_whole: bool) -> int | None:
        """Writes down what differs. None when another worker did it. Returns how many."""

    def match_portal(self, statement_id: UUID, provider: str) -> int:
        """Writes down what the portal has and we have not. Returns how many."""

    def close_settled(self) -> int:
        """Those where the other side has come by now, or the money has an owner."""

    def lock(self, difference_id: UUID) -> OpenDifference | None: ...

    def save(self, difference: OpenDifference) -> None: ...


class RefundOrders(Protocol):
    def add(self, order: RefundOrder) -> None: ...

    def save(self, order: RefundOrder) -> None: ...

    def lock(self, order_id: UUID) -> RefundOrder | None:
        """The refund's own payment has the same id. Lock the bill first."""

    def is_returning(self, received_id: UUID) -> bool: ...

    def alone(self, payment_id: UUID | None, received_id: UUID | None) -> Money | None:
        """What people have sent back of this so far without a second person."""

    def alone_since(self, person_id: UUID, moment: datetime) -> Money | None:
        """What this person sent back since then without a second person. Nobody else can ask in
        their name until the transaction ends, so that two at once do not both fit."""

    def for_parcel(self, parcel_id: UUID) -> Money | None:
        """What went back for this parcel, or is about to."""

    def is_receipt_known(self, receipt: str) -> bool:
        """As money that came in, or as another refund."""


GOODS, PRICE = "goods", "price"
"""The parts of a claim, as claims name them."""


@dataclass(frozen=True)
class PayableClaim:
    """What is left to be paid of a claim right now. `deciders` prepared or decided it."""

    claim_id: UUID
    parcel_id: UUID
    seller_id: UUID
    currency: str
    left: Mapping[str, Decimal]
    deciders: frozenset[UUID]
    opened_at: datetime


class ClaimsToPay(Protocol):
    """Claims decide and never move money. We move it and never decide."""

    def payable(self, claim_id: UUID) -> PayableClaim | None:
        """None when nothing may be paid: not decided, paid, on hold, or objected to."""

    def paid(self, claim_id: UUID, part: str, reference: str, paid_at: datetime) -> None:
        """The money has left. Always taken, whatever happened to the claim."""


class PayoutNumbers(Protocol):
    def current(self, seller_id: UUID) -> PayoutNumber | None: ...

    def lock_current(self, seller_id: UUID) -> PayoutNumber | None:
        """Nobody else changes it until the transaction ends, also when there is none."""

    def replace(self, fresh: PayoutNumber) -> None:
        """Ends the one before, which is kept."""


class PayoutOrders(Protocol):
    def hold_claim(self, claim_id: UUID) -> None:
        """Two people do not begin to pay one claim at once."""

    def is_paying(self, claim_id: UUID) -> bool:
        """Begun and not failed or declined, or paid."""

    def add(self, order: PayoutOrder) -> None: ...

    def save(self, order: PayoutOrder) -> None: ...

    def lock(self, order_id: UUID) -> PayoutOrder | None: ...


class PayoutRules(Protocol):
    def payout_number_wait(self, moment: datetime) -> timedelta: ...


class SellerAdministrators(Protocol):
    def tell_payout_number_changed(self, seller_id: UUID) -> None:
        """Each of them, on their own phone."""


class ParcelStandings(Protocol):
    def waits_to_leave(self, parcel_id: UUID) -> bool:
        """It can still be cancelled."""


class RefundLimits(Protocol):
    """What one person of finance may send back without a second."""

    def alone_up_to(self, moment: datetime) -> Decimal:
        """Of one payment."""

    def alone_in_a_day(self, moment: datetime) -> Decimal: ...


@dataclass(frozen=True)
class PaymentTimes:
    callback_wait: timedelta
    unknown_deadline: timedelta
    budget: QueryBudget


class PaymentRules(Protocol):
    def at(self, moment: datetime) -> PaymentTimes: ...
