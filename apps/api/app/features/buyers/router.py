"""What somebody without an account can do with their own parcel."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr

from app.features.buyers.commands.entering import Entered, NotMatched, OpenVisit
from app.features.buyers.commands.refusals import digits_needed, no_number, nothing_open
from app.features.buyers.commands.throttle import CodeThrottle, WayInThrottle
from app.features.buyers.domain.code_state import Arrival, CodeState
from app.features.buyers.domain.progress import Progress, progress_of
from app.features.buyers.domain.story import MissedReason, Spot, StepKind
from app.features.buyers.domain.visit import Standing
from app.features.buyers.domain.waiting import Place, Wait
from app.features.buyers.ports import Payment
from app.features.buyers.queries import ParcelPage
from app.features.buyers.wiring import (
    BuyerPartners,
    buyer_queries,
    code_throttle,
    entering,
    find_visit,
    following,
    way_in_throttle,
)
from app.shared.access import Permission
from app.shared.http.access import by_an_opened_parcel, open_to_everyone, requires
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import CurrentKernel, RequestModel
from app.shared.http.kernel import context_for
from app.shared.http.reads import AnonymousReads
from app.shared.http.views import ReadView
from app.shared.http.writes import AnonymousWrites, Replay, SignedInWrites, replays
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
ROUTERS = (router, links_router)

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


def current_partners(request: Request) -> BuyerPartners:
    partners: BuyerPartners = request.app.state.buyer_partners
    return partners


def current_code_throttle(request: Request) -> CodeThrottle:
    return code_throttle(request.app.state.rate_limiter)


Readable = Annotated[OpenVisit, Depends(readable_parcel)]
Partners = Annotated[BuyerPartners, Depends(current_partners)]
Codes = Annotated[CodeThrottle, Depends(current_code_throttle)]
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
    seller: str
    contents: str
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
    sealed_goods: str | None = Field(description="Stays shut until the code was given.")
    wait: WaitView | None = Field(description="While it waits at its place.")
    expected_on: date | None
    is_late: bool
    accepted_at: datetime | None
    missed: MissedView | None
    refused_at: datetime | None = Field(
        description="Whoever holds it wrote that the recipient does not want it. Their code still"
        " works."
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


def _page(page: ParcelPage) -> dict[str, Any]:
    parcel = page.parcel
    named = (
        "number",
        "seller",
        "contents",
        "status",
        "goes_back",
        "is_in_doubt",
        "is_code_locked",
        "sealed_goods",
    )
    money = MoneyView(amount=parcel.amount, currency=parcel.currency, state=parcel.payment)
    return {
        **{name: getattr(parcel, name) for name in named},
        "expected_on": parcel.expected_on,
        "is_late": parcel.is_late,
        "place": _place(parcel.place) if parcel.place else None,
        "door": DoorView(area=parcel.door.area, near=parcel.door.near) if parcel.door else None,
        "money": money if parcel.payment != "nothing" else None,
        "wait": _wait(page.wait) if page.wait and not parcel.goes_back else None,
        "accepted_at": page.accepted_at,
        "missed": MissedView(**vars(page.missed)) if page.missed else None,
        "refused_at": page.refused_at,
        "refusal_in_doubt": parcel.refusal_in_doubt,
        "object_until": page.object_until,
        "steps": [
            StepView(
                kind=step.kind, at=step.at, spot=_spot(step.spot), is_confirmed=step.is_confirmed
            )
            for step in page.steps
        ],
        "has_earlier_steps": parcel.has_earlier_news,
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
    def load(session: Any) -> dict[str, str]:
        found = find_visit(session, reads.context, token)
        return {"standing": found.visit.standing.value if found else "nobody"}

    return reads.run(load, view=StandingView)


@router.get("/glimpse", response_model=GlimpseView)
def glimpse(reads: AnonymousReads, opened: Opened) -> Any:
    return reads.run(lambda _: {"progress": progress_of(opened.parcel.status)}, view=GlimpseView)


@router.get("/parcel", response_model=MyParcelView)
def see_my_parcel(reads: AnonymousReads, opened: Readable, partners: Partners) -> Any:
    """403 `digits_needed` for a browser that opened a link after somebody else had."""
    now = reads.context.now()
    return reads.run(
        lambda session: _page(buyer_queries(session, partners, now).parcel(opened.parcel.id)),
        view=MyParcelView,
    )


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
        following(uow, partners).ask_for_the_code(opened, codes)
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
