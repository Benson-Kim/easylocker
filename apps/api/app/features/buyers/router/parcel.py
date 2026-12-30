"""What somebody without an account can do with their own parcel."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AwareDatetime, BaseModel, Field, SecretStr

from app.features.buyers.commands.entering import Entered, NotMatched, OpenVisit
from app.features.buyers.commands.refusals import (
    digits_needed,
    no_number,
    nothing_open,
    phone_check_needed,
)
from app.features.buyers.commands.throttle import (
    CheckThrottle,
    CodeThrottle,
    CollectorThrottle,
    WayInThrottle,
)
from app.features.buyers.domain.code_state import Arrival, CodeState
from app.features.buyers.domain.payment import PaymentPage, PaymentStatus, When
from app.features.buyers.domain.phone_check import Wish
from app.features.buyers.domain.progress import Progress, progress_of
from app.features.buyers.domain.story import MissedReason, Spot, StepKind
from app.features.buyers.domain.visit import Standing
from app.features.buyers.domain.waiting import Place, Wait
from app.features.buyers.ports import NoMoreTime, Payment, RefusalReason
from app.features.buyers.queries import ParcelPage
from app.features.buyers.wiring import (
    BuyerPartners,
    buyer_queries,
    check_throttle,
    code_throttle,
    collector_throttle,
    deciding,
    entering,
    find_visit,
    following,
    paying,
    proving,
    way_in_throttle,
)
from app.features.cases.queries import CaseQueries
from app.features.messages.wiring import Kind
from app.shared.access import Permission
from app.shared.http.access import by_an_opened_parcel, open_to_everyone, requires
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import CurrentKernel, RequestModel
from app.shared.http.kernel import context_for
from app.shared.http.reads import AnonymousReads
from app.shared.http.views import ReadView
from app.shared.http.writes import AnonymousWrites, Replay, SignedInWrites, replays
from app.shared.keys import KeyRing
from app.shared.outcomes import Refused
from app.shared.reference import reference_for
from app.shared.request_context import Actor
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from easylocker_rules import find_tracking_number
from easylocker_rules.custody import ParcelState

LONGEST_PASTE = 600

router = APIRouter(prefix="/my-parcel", tags=["my-parcel"])
links_router = APIRouter(prefix="/parcels", tags=["my-parcel"])

_bearer = HTTPBearer(
    auto_error=False,
    scheme_name="ParcelVisit",
    description="The visit_token of whoever opened one parcel. It is no sign-in.",
)


def visit_token(
    sent: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Secret | None:
    return Secret(sent.credentials) if sent else None


def current_throttle(request: Request, address: CurrentAddress) -> WayInThrottle:
    return way_in_throttle(request.app.state.rate_limiter, address)


VisitToken = Annotated[Secret | None, Depends(visit_token)]
Throttle = Annotated[WayInThrottle, Depends(current_throttle)]


def opened_parcel(request: Request, kernel: CurrentKernel, token: VisitToken) -> OpenVisit:
    context = context_for(request, kernel, Actor.anonymous())
    found = kernel.read(lambda session: find_visit(session, context, token))
    if found is None:
        raise nothing_open()
    return found


OPENED = by_an_opened_parcel(opened_parcel)
Opened = Annotated[OpenVisit, Depends(opened_parcel)]


def readable_parcel(opened: Opened) -> OpenVisit:
    if opened.visit.standing is Standing.LINK:
        raise digits_needed()
    return opened


def owned_parcel(opened: Opened) -> OpenVisit:
    if opened.visit.standing is not Standing.OWNER:
        raise digits_needed()
    return opened


def parcel_of_the_phone(kernel: CurrentKernel, opened: Opened) -> OpenVisit:
    """For what can cost them the parcel. Number and digits are known to more than one person."""
    if not opened.visit.holds_the_phone(kernel.clock.now()):
        raise phone_check_needed()
    return opened


def current_partners(request: Request) -> BuyerPartners:
    partners: BuyerPartners = request.app.state.buyer_partners
    return partners


def current_code_throttle(request: Request) -> CodeThrottle:
    return code_throttle(request.app.state.rate_limiter)


Readable = Annotated[OpenVisit, Depends(readable_parcel)]
Owned = Annotated[OpenVisit, Depends(owned_parcel)]
OfThePhone = Annotated[OpenVisit, Depends(parcel_of_the_phone)]
Partners = Annotated[BuyerPartners, Depends(current_partners)]
Codes = Annotated[CodeThrottle, Depends(current_code_throttle)]


def current_check_throttle(request: Request) -> CheckThrottle:
    return check_throttle(request.app.state.rate_limiter)


def current_collector_throttle(request: Request) -> CollectorThrottle:
    return collector_throttle(request.app.state.rate_limiter)


def current_check_keys(request: Request) -> KeyRing:
    keys: KeyRing = request.app.state.phone_check_keys
    return keys


Checks = Annotated[CheckThrottle, Depends(current_check_throttle)]
Collectors = Annotated[CollectorThrottle, Depends(current_collector_throttle)]
CheckKeys = Annotated[KeyRing, Depends(current_check_keys)]
Digits = Annotated[SecretStr, Field(min_length=4, max_length=4)]


class NumberAndDigits(RequestModel):
    number: str = Field(
        min_length=1,
        max_length=LONGEST_PASTE,
        description="The 13 digits, with or without spaces, or the whole message they came in.",
    )
    digits: Digits = Field(description="The last four of the phone the parcel was sent to.")


class OnlyDigits(RequestModel):
    digits: Digits


class SentLink(RequestModel):
    link_token: SecretStr = Field(min_length=20, max_length=100)


class AskedWish(RequestModel):
    wish: Literal["other_collector", "other_place", "refuse", "see"]
    language: Literal["en", "sw"] | None = None


CheckCode = Annotated[SecretStr, Field(min_length=6, max_length=6)]


class CheckAnswer(RequestModel):
    code: CheckCode


class LockedNumber(RequestModel):
    number: str = Field(min_length=1, max_length=LONGEST_PASTE)
    language: Literal["en", "sw"] | None = None


class LockedNumberAnswer(CheckAnswer):
    check_token: SecretStr = Field(min_length=20, max_length=100)


class RefusedBecause(RequestModel):
    reason: RefusalReason


class CollectorName(RequestModel):
    name: str = Field(min_length=1, max_length=200, description="First and last, as on the ID.")


class ChosenMessages(RequestModel):
    language: Literal["en", "sw"]
    stopped: list[Literal["coming", "last_day", "late"]] = Field(max_length=3)


class CheckAskedView(BaseModel):
    check_token: str = Field(description="Send it with the code. It says nothing about the number.")


class CollectorView(ReadView):
    name: str | None
    since: datetime | None
    removed_at: datetime | None
    code_was_replaced: bool = Field(
        description="With `removed_at`. When false the one who was named may still know the code."
    )
    can_be_named: bool


class LastDayOnThePage(RequestModel):
    last_day: AwareDatetime = Field(
        description="As the page showed it, so that two presses are one."
    )


class MoreTimeView(ReadView):
    """It costs nothing. Either the three about the offer are set or `not_possible` is."""

    was_given: bool
    last_day: datetime | None
    new_last_day: datetime | None
    times_left: int
    not_possible: NoMoreTime | None


class PayToView(BaseModel):
    kind: Literal["TILL", "POCHI"]
    number: str | None = Field(
        description="Empty for Pochi la Biashara, which is a phone number: whoever has the parcel"
        " shows it."
    )
    ends_in: str
    name: str | None = Field(description="As the seller typed it. Nobody checked it.")


class ClaimView(BaseModel):
    at: datetime
    seller_asked_at: datetime | None = Field(description="Empty while nobody was reached.")
    seller_reminded_at: datetime | None
    remind_at: datetime
    wait_until: datetime = Field(description="Then they wait or go, and the days stand still.")
    support_asks_at: datetime
    wait_ended_at: datetime | None = Field(description="The days count again since then.")


class MoneyBackView(BaseModel):
    since: datetime
    said_repaid_at: datetime | None = Field(description="The seller's word only.")
    settled_at: datetime | None


class PaymentView(ReadView):
    amount: Decimal
    currency: str
    status: PaymentStatus
    when: When = Field(description="`now` while the parcel can be given to them.")
    pay_to: PayToView | None = Field(description="Only `now`, and not once they said they paid.")
    name_withheld: bool = Field(
        description="`pay_to` would name a seller who asked for no names. It comes once the phone"
        " was checked, and the counter shows it to whoever pays."
    )
    claim: ClaimView | None = Field(description="While the seller has not answered.")
    answered_at: datetime | None
    may_say_paid: bool
    money_back: MoneyBackView | None = Field(
        description="The parcel never came to them, and the seller may have the money."
    )


class SentItem(BaseModel):
    kind: Kind
    at: datetime


class SentView(ReadView):
    items: list[SentItem] = Field(description="The newest 20 to the number the parcel has now.")


class PreferencesView(ReadView):
    language: Literal["en", "sw"]
    stopped: list[str]
    can_be_stopped: list[str]
    saved_at: datetime | None


class RefusalView(BaseModel):
    at: datetime
    by_themselves: bool = Field(description="False when whoever holds the parcel wrote it.")


class EnteredView(BaseModel):
    """An unknown number and wrong digits are one answer: `no_match`."""

    result: Literal["matched", "no_match"]
    standing: Standing | None = None
    tries_left: int | None = Field(
        None, description="With `no_match`. The answer to the last one is 429 `too_many_tries`."
    )
    visit_token: str | None = Field(
        None,
        description="Send it as a bearer token to these routes. It is shown only here. Empty when"
        " the one that was sent goes on.",
    )


class StandingView(ReadView):
    standing: Literal["nobody", "link", "reader", "owner"] = Field(
        description="`link` sees that a parcel exists, `reader` may read, `owner` gave the digits."
    )
    holds_the_phone: bool = Field(
        description="They typed a code we sent to it, so they may decide about the parcel."
    )


class GlimpseView(ReadView):
    progress: Progress


class SpotView(BaseModel):
    name: str
    area: str


class HoursView(BaseModel):
    opens: str = Field(description="As `08:00`, by the clock of the place.")
    closes: str = Field(description="`00:00` is the end of that day.")


class DayView(BaseModel):
    on: date
    hours: list[HoursView] = Field(description="Empty when it stays closed all day.")
    is_unusual: bool = Field(description="Set for this date alone, as for a holiday.")


class WaitingPlaceView(SpotView):
    landmark: str | None
    days: list[DayView] = Field(description="Two weeks from today on.")
    gives_out: bool = Field(description="False while no parcel can be collected there.")
    out_since: datetime | None
    last_heard_at: datetime | None
    is_silent: bool = Field(
        description="Nobody heard from it although it was open for hours, so the news may be old."
    )


class DoorView(BaseModel):
    area: str | None
    near: str


class MoneyView(BaseModel):
    amount: Decimal
    currency: str
    state: Payment = Field(
        description="`said_paid` waits for the seller to say that it came: nobody pays twice."
    )


class WaitView(BaseModel):
    until: datetime | None = Field(description="Empty while the time stands still.")
    days_left: int | None = Field(description="What is left of the time that stands still.")


class MissedView(BaseModel):
    at: datetime
    reason: MissedReason


class StepView(BaseModel):
    kind: StepKind
    at: datetime
    spot: SpotView | None
    is_confirmed: bool = Field(description="False when only one side has told us so far.")


class MyParcelView(ReadView):
    number: str
    seller: str | None
    contents: str | None
    status: ParcelState
    goes_back: bool
    is_in_doubt: bool = Field(
        description="Somebody looks into whether the place really has it. Do not send anyone there."
    )
    is_code_locked: bool = Field(
        description="Too many wrong codes were typed. Nobody is given it before a person checked."
    )
    place: WaitingPlaceView | None = Field(description="Where it is collected.")
    door: DoorView | None = Field(description="Where it is brought.")
    money: MoneyView | None = Field(description="What the recipient pays the seller.")
    is_sealed: bool = Field(description="Stays shut until the seller was paid.")
    sealed_goods: str | None = Field(description="Why it is sealed.")
    names_withheld: bool = Field(
        description="The seller asked for it. `seller`, `contents` and `sealed_goods` are empty"
        " until the phone was checked, for which the wish is `see`."
    )
    wait: WaitView | None = Field(description="While it waits at its place.")
    expected_on: date | None
    is_late: bool
    accepted_at: datetime | None
    missed: MissedView | None
    refusal: RefusalView | None = Field(
        description="It is not wanted, by what they or whoever holds it said. It says more than"
        " `status`. Their code works until the parcel leaves."
    )
    refused_early_at: datetime | None = Field(
        description="The recipient refused it here before it left the seller, so it is cancelled."
    )
    refusal_in_doubt: bool = Field(
        description="A person finds out first whether it is true. Until then it goes nowhere."
    )
    object_until: datetime | None = Field(
        description="What the SMS about the refusal said. It goes back after that, unless they say"
        " on `/my-parcel/not-refused` or by phone that they did not refuse. Empty while nobody was"
        " told, and in doubt."
    )
    steps: list[StepView] = Field(description="Newest first.")
    has_earlier_steps: bool
    has_report: bool = Field(
        description="They said that something is wrong, and it is not closed. False too for whoever"
        " has not given the digits."
    )


class DoneView(BaseModel):
    done: Literal[True] = True


class CodeStateView(ReadView):
    kind: Literal["ready", "sent", "too_often", "locked", "not_yet", "cannot_send", "not_needed"]
    sent_at: datetime | None = None
    arrival: Arrival | None = Field(None, description="What the network said about the SMS.")
    is_another: bool = Field(False, description="An earlier code has stopped working.")
    is_for_a_place: bool = Field(False, description="False when a rider brings it to a door.")
    again_at: datetime | None = None
    times: int | None = None
    per: Literal["hour", "day"] | None = None
    reference: str | None = None


class LeftView(BaseModel):
    left: Literal[True] = True


class BuyerLinkView(BaseModel):
    link_token: str = Field(description="Goes into the address the buyer gets. Shown only here.")
    expires_at: datetime


def _spot(spot: Spot | None) -> SpotView | None:
    return SpotView(name=spot.name, area=spot.area) if spot else None


def _place(place: Place) -> WaitingPlaceView:
    days = [
        DayView(
            on=day.on,
            hours=[HoursView(opens=f"{a:%H:%M}", closes=f"{b:%H:%M}") for a, b in day.hours],
            is_unusual=day.is_unusual,
        )
        for day in place.days
    ]
    return WaitingPlaceView(**{**vars(place), "days": days})


def _wait(wait: Wait) -> WaitView:
    return WaitView(until=wait.until, days_left=wait.days_left)


def _page(page: ParcelPage, *, has_report: bool) -> dict[str, Any]:
    parcel = page.parcel
    named = (
        "number",
        "seller",
        "contents",
        "status",
        "goes_back",
        "is_in_doubt",
        "is_code_locked",
        "is_sealed",
        "sealed_goods",
    )
    money = MoneyView(amount=parcel.amount, currency=parcel.currency, state=parcel.payment)
    return {
        **{name: getattr(parcel, name) for name in named},
        "names_withheld": page.names_withheld,
        "expected_on": parcel.expected_on,
        "is_late": parcel.is_late,
        "place": _place(parcel.place) if parcel.place else None,
        "door": DoorView(area=parcel.door.area, near=parcel.door.near) if parcel.door else None,
        "money": money if parcel.payment != "nothing" else None,
        "wait": _wait(page.wait) if page.wait and not parcel.goes_back else None,
        "accepted_at": page.accepted_at,
        "missed": MissedView(**vars(page.missed)) if page.missed else None,
        "refusal": RefusalView(**vars(page.refusal)) if page.refusal else None,
        "refused_early_at": page.refused_early_at,
        "refusal_in_doubt": parcel.refusal_in_doubt,
        "object_until": page.object_until,
        "steps": [
            StepView(
                kind=step.kind, at=step.at, spot=_spot(step.spot), is_confirmed=step.is_confirmed
            )
            for step in page.steps
        ],
        "has_earlier_steps": parcel.has_earlier_news,
        "has_report": has_report,
    }


def _payment(page: PaymentPage) -> dict[str, Any]:
    payment = page.payment
    return {
        "amount": payment.amount,
        "currency": payment.currency,
        "status": payment.status,
        "when": page.when,
        "name_withheld": page.name_withheld,
        "pay_to": PayToView(**vars(page.pay_to)) if page.pay_to else None,
        "claim": ClaimView(**vars(payment.claim)) if payment.claim else None,
        "answered_at": payment.answered_at,
        "may_say_paid": page.may_say_paid,
        "money_back": MoneyBackView(**vars(payment.money_back)) if payment.money_back else None,
    }


def _code_state(state: CodeState, request_id: str) -> dict[str, Any]:
    is_wait = state.kind == "too_often"
    return {
        "kind": state.kind,
        "sent_at": None if is_wait else state.at,
        "again_at": state.at if is_wait else None,
        "arrival": state.arrival,
        "is_another": state.is_another,
        "is_for_a_place": state.is_for_a_place,
        "times": state.times,
        "per": state.per,
        "reference": reference_for(request_id) if state.kind == "cannot_send" else None,
    }


def _shown(result: Entered | NotMatched | Refused) -> EnteredView | Refused:
    if isinstance(result, Refused):
        return result
    if isinstance(result, NotMatched):
        return EnteredView(result="no_match", tries_left=result.tries_left)
    token = result.visit_token.reveal() if result.visit_token else None
    return EnteredView(result="matched", standing=result.standing, visit_token=token)


@router.post("/open", response_model=EnteredView, dependencies=[open_to_everyone()])
@replays(Replay.withheld())
def open_my_parcel(
    sent: NumberAndDigits, writes: AnonymousWrites, token: VisitToken, throttle: Throttle
) -> Any:
    """429 `too_many_tries` comes after 5 wrong tries on a number in 15 minutes from one address, 6
    in a day, or 10 in a day from everywhere, whether or not the number exists. An address with
    many wrong tries has one look at each number. A right try costs nothing, and neither does 422
    `invalid_number`."""
    throttle.arrive()
    typed = find_tracking_number(sent.number)
    if typed is None:
        raise no_number()
    number, digits = Secret(typed), Secret(sent.digits.get_secret_value())
    return writes.run(
        lambda uow: _shown(entering(uow).with_number(number, digits, throttle, token)),
        view=EnteredView,
    )


@router.post("/link", response_model=EnteredView, dependencies=[open_to_everyone()])
@replays(Replay.withheld())
def open_a_link(
    sent: SentLink, writes: AnonymousWrites, token: VisitToken, throttle: Throttle
) -> Any:
    """Whoever sends it first may read, and everybody after them only sees that a parcel exists.
    Send it when a person pressed a button and never when a page is loaded: message apps load
    pages by themselves to show what is behind a link."""
    throttle.arrive()
    link = Secret(sent.link_token.get_secret_value())
    return writes.run(lambda uow: _shown(entering(uow).with_link(link, token)), view=EnteredView)


@router.post("/digits", response_model=EnteredView, dependencies=[OPENED])
@replays(Replay.withheld())
def give_the_digits(
    sent: OnlyDigits, writes: AnonymousWrites, token: VisitToken, throttle: Throttle
) -> Any:
    """Makes the visit that is open one of the owner."""
    digits = Secret(sent.digits.get_secret_value())
    return writes.run(
        lambda uow: _shown(entering(uow).with_digits(token, digits, throttle)), view=EnteredView
    )


@router.post("/leave", response_model=LeftView, dependencies=[open_to_everyone()])
def leave_my_parcel(writes: AnonymousWrites, token: VisitToken) -> Any:
    """Harmless when nothing is open."""

    def work(uow: UnitOfWork) -> LeftView:
        entering(uow).leave(token)
        return LeftView()

    return writes.run(work, view=LeftView)


@router.get("", response_model=StandingView, dependencies=[open_to_everyone()])
def how_far_this_browser_is(reads: AnonymousReads, token: VisitToken) -> Any:
    def load(session: Any) -> dict[str, Any]:
        found = find_visit(session, reads.context, token)
        return {
            "standing": found.visit.standing.value if found else "nobody",
            "holds_the_phone": bool(found and found.visit.holds_the_phone(reads.context.now())),
        }

    return reads.run(load, view=StandingView)


@router.get("/glimpse", response_model=GlimpseView)
def glimpse(reads: AnonymousReads, opened: Opened) -> Any:
    return reads.run(lambda _: {"progress": progress_of(opened.parcel.status)}, view=GlimpseView)


@router.get("/parcel", response_model=MyParcelView)
def see_my_parcel(reads: AnonymousReads, opened: Readable, partners: Partners) -> Any:
    """403 `digits_needed` for a browser that opened a link after somebody else had."""
    now, visit, parcel_id = reads.context.now(), opened.visit, opened.parcel.id

    def load(session: Any) -> dict[str, Any]:
        page = buyer_queries(session, partners, now).parcel(
            parcel_id, holds_the_phone=visit.holds_the_phone(now)
        )
        is_owner = visit.standing is Standing.OWNER
        case = CaseQueries(session).newest(parcel_id) if is_owner else None
        return _page(page, has_report=case is not None and case.closed_at is None)

    return reads.run(load, view=MyParcelView)


@router.post("/accept", response_model=DoneView)
def say_that_it_is_mine(writes: AnonymousWrites, opened: Readable, partners: Partners) -> Any:
    """Before it leaves the seller. After that 409 `already_left`."""

    def work(uow: UnitOfWork) -> DoneView:
        following(uow, partners).accept(opened)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.post("/not-refused", response_model=DoneView)
def say_that_i_did_not_refuse(writes: AnonymousWrites, opened: Readable, partners: Partners) -> Any:
    """The parcel goes nowhere until a person has spoken to them. Saying it twice changes nothing.
    409 `not_refused` when nobody wrote a refusal down."""

    def work(uow: UnitOfWork) -> DoneView:
        following(uow, partners).deny_refusal(opened)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.get("/code", response_model=CodeStateView)
def what_became_of_my_code(
    reads: AnonymousReads, opened: Readable, partners: Partners, codes: Codes
) -> Any:
    """Never the code itself. `not_needed` when nobody can be given this parcel now."""
    context, parcel_id = reads.context, opened.parcel.id
    used_up = codes.used_up(parcel_id)
    return reads.run(
        lambda session: _code_state(
            buyer_queries(session, partners, context.now()).code(parcel_id, used_up),
            context.request_id,
        ),
        view=CodeStateView,
    )


@router.post("/code", response_model=DoneView)
def send_my_code_again(
    writes: AnonymousWrites, opened: Readable, partners: Partners, codes: Codes
) -> Any:
    """By SMS to the phone on the parcel. 409 `code_locked`, `not_there_yet` or `no_code_needed`,
    and 429 `asked_too_often` after 3 in an hour or 6 in a day. Within two minutes of the last one
    it succeeds and nothing more is sent."""

    def work(uow: UnitOfWork) -> DoneView:
        following(uow, partners).ask_for_the_code(opened.parcel.id, codes)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.post("/phone-checks", response_model=DoneView)
def send_a_code_that_proves_the_phone(
    sent: AskedWish,
    writes: AnonymousWrites,
    opened: Readable,
    partners: Partners,
    checks: Checks,
    keys: CheckKeys,
) -> Any:
    """To the phone on the parcel. The answer is the same when none is sent, after 3 in a day. A
    new one stops the one before it."""

    def work(uow: UnitOfWork) -> DoneView:
        proving(uow, partners, keys).ask(opened, Wish(sent.wish), checks, sent.language)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.post("/phone-checks/answer", response_model=EnteredView)
@replays(Replay.withheld())
def type_the_code_that_proves_the_phone(
    sent: CheckAnswer,
    writes: AnonymousWrites,
    opened: Readable,
    partners: Partners,
    checks: Checks,
    keys: CheckKeys,
) -> Any:
    """Good for this browser and this parcel for 14 days. 429 `too_many_tries` after 5."""
    code = Secret(sent.code.get_secret_value())
    return writes.run(
        lambda uow: _shown(proving(uow, partners, keys).answer(opened, code, checks)),
        view=EnteredView,
        whose=str(opened.visit.id),
    )


@router.post(
    "/phone-checks/locked-number",
    response_model=CheckAskedView,
    dependencies=[open_to_everyone()],
)
@replays(Replay.withheld())
def ask_for_the_way_in_past_a_lock(
    sent: LockedNumber,
    writes: AnonymousWrites,
    partners: Partners,
    throttle: Throttle,
    checks: Checks,
    keys: CheckKeys,
) -> Any:
    """For a number whose tries have run out. Only then is a code sent, and only when there is such
    a parcel. The answer never says so."""
    throttle.arrive()
    typed = find_tracking_number(sent.number)
    if typed is None:
        raise no_number()
    number = Secret(typed)

    def work(uow: UnitOfWork) -> CheckAskedView:
        token = proving(uow, partners, keys).ask_to_see(number, checks, throttle, sent.language)
        return CheckAskedView(check_token=token.reveal())

    return writes.run(work, view=CheckAskedView)


@router.post(
    "/phone-checks/locked-number/answer",
    response_model=EnteredView,
    dependencies=[open_to_everyone()],
)
@replays(Replay.withheld())
def get_in_past_a_lock(
    sent: LockedNumberAnswer,
    writes: AnonymousWrites,
    token: VisitToken,
    partners: Partners,
    throttle: Throttle,
    checks: Checks,
    keys: CheckKeys,
) -> Any:
    throttle.arrive()
    code = Secret(sent.code.get_secret_value())
    asked = Secret(sent.check_token.get_secret_value())
    return writes.run(
        lambda uow: _shown(proving(uow, partners, keys).answer_to_see(asked, code, checks, token)),
        view=EnteredView,
    )


@router.post("/refuse", response_model=DoneView)
def refuse_my_parcel(
    sent: RefusedBecause, writes: AnonymousWrites, opened: OfThePhone, partners: Partners
) -> Any:
    """Before it leaves the seller it is cancelled, and at a shop it goes back. 409 on the road:
    then they tell whoever brings it. Saying it twice is harmless."""

    def work(uow: UnitOfWork) -> DoneView:
        deciding(uow, partners).refuse(opened.parcel.id, sent.reason, "phone_check")
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.get("/collector", response_model=CollectorView)
def who_else_may_collect(reads: AnonymousReads, opened: Owned, partners: Partners) -> Any:
    now, parcel_id = reads.context.now(), opened.parcel.id
    return reads.run(
        lambda session: vars(buyer_queries(session, partners, now).collector(parcel_id)),
        view=CollectorView,
    )


@router.post("/collector", response_model=DoneView)
def let_somebody_else_collect(
    sent: CollectorName,
    writes: AnonymousWrites,
    opened: OfThePhone,
    partners: Partners,
    collectors: Collectors,
) -> Any:
    """409 `not_for_collecting` unless it waits at a shop or is on its way to one."""

    def work(uow: UnitOfWork) -> DoneView:
        deciding(uow, partners).let_collect(opened.parcel.id, sent.name, "phone_check", collectors)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.post("/collector/remove", response_model=DoneView)
def let_nobody_else_collect(
    writes: AnonymousWrites, opened: OfThePhone, partners: Partners, collectors: Collectors
) -> Any:
    """The code is replaced when it was sent already."""

    def work(uow: UnitOfWork) -> DoneView:
        deciding(uow, partners).let_nobody_collect(opened.parcel.id, "phone_check", collectors)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.get("/more-time", response_model=MoreTimeView)
def whether_there_is_more_time(reads: AnonymousReads, opened: Owned, partners: Partners) -> Any:
    return reads.run_recorded(
        lambda uow: vars(partners.more_time(uow).of(opened.parcel.id)), view=MoreTimeView
    )


@router.post("/more-time", response_model=DoneView)
def give_me_more_time(
    sent: LastDayOnThePage, writes: AnonymousWrites, opened: Owned, partners: Partners
) -> Any:
    """409 with what `not_possible` would say when it is not possible any more."""

    def work(uow: UnitOfWork) -> DoneView:
        partners.more_time(uow).give(opened.parcel.id, sent.last_day)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.get("/payment", response_model=PaymentView)
def what_i_pay_the_seller(reads: AnonymousReads, opened: Owned, partners: Partners) -> Any:
    """409 `nothing_to_pay` when nothing was agreed."""
    holds = opened.visit.holds_the_phone(reads.context.now())
    return reads.run_recorded(
        lambda uow: _payment(paying(uow, partners).page(opened.parcel.id, holds_the_phone=holds)),
        view=PaymentView,
    )


@router.post("/payment/said-paid", response_model=DoneView)
def say_that_i_paid(writes: AnonymousWrites, opened: Owned, partners: Partners) -> Any:
    """It releases nothing. 409 `not_to_be_paid_now` or `said_often_enough`."""

    def work(uow: UnitOfWork) -> DoneView:
        paying(uow, partners).say_paid(opened.parcel.id)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.get("/messages", response_model=SentView)
def what_we_sent(reads: AnonymousReads, opened: Readable, partners: Partners) -> Any:
    """For "is this SMS real?". When and of what kind, never what it said."""
    now, parcel_id = reads.context.now(), opened.parcel.id

    def load(session: Any) -> dict[str, Any]:
        sent = buyer_queries(session, partners, now).sent(parcel_id)
        return {"items": [SentItem(kind=Kind(item.kind), at=item.at) for item in sent]}

    return reads.run(load, view=SentView)


@router.get("/preferences", response_model=PreferencesView)
def which_messages_i_want(reads: AnonymousReads, opened: Owned, partners: Partners) -> Any:
    now, parcel_id = reads.context.now(), opened.parcel.id

    def load(session: Any) -> dict[str, Any]:
        chosen = buyer_queries(session, partners, now).preferences(parcel_id)
        return {
            "language": chosen.language,
            "stopped": sorted(chosen.stopped),
            "can_be_stopped": sorted(chosen.can_be_stopped),
            "saved_at": chosen.saved_at,
        }

    return reads.run(load, view=PreferencesView)


@router.post("/preferences", response_model=DoneView)
def choose_my_messages(
    sent: ChosenMessages, writes: AnonymousWrites, opened: Owned, partners: Partners
) -> Any:
    """For every later message to the phone of this parcel. What somebody needs to get a parcel
    cannot be stopped."""

    def work(uow: UnitOfWork) -> DoneView:
        partners.chooses(uow).choose(opened.parcel.id, sent.language, sent.stopped)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@links_router.post(
    "/{parcel_id}/buyer-links",
    status_code=201,
    response_model=BuyerLinkView,
    dependencies=[requires(Permission.PARCELS_BOOK)],
)
@replays(Replay.withheld())
def make_a_link_for_the_buyer(parcel_id: UUID, writes: SignedInWrites, throttle: Throttle) -> Any:
    """For the seller to pass on. None of our own messages carries a link."""

    def work(uow: UnitOfWork) -> BuyerLinkView:
        made = entering(uow).make_link(parcel_id, throttle)
        return BuyerLinkView(link_token=made.link_token.reveal(), expires_at=made.expires_at)

    return writes.run(
        work,
        permit=lambda uow: uow.context.actor.scope_for(Permission.PARCELS_BOOK),
        view=BuyerLinkView,
        status_code=201,
    )
