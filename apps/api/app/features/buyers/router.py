"""What somebody without an account can do with their own parcel."""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr

from app.features.buyers.commands.entering import Entered, NotMatched, OpenVisit
from app.features.buyers.commands.refusals import no_number, nothing_open
from app.features.buyers.commands.throttle import WayInThrottle
from app.features.buyers.domain.progress import Progress, progress_of
from app.features.buyers.domain.visit import Standing
from app.features.buyers.wiring import entering, find_visit, way_in_throttle
from app.shared.access import Permission
from app.shared.http.access import by_an_opened_parcel, open_to_everyone, requires
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import CurrentKernel, RequestModel
from app.shared.http.kernel import context_for
from app.shared.http.reads import AnonymousReads
from app.shared.http.views import ReadView
from app.shared.http.writes import AnonymousWrites, Replay, SignedInWrites, replays
from app.shared.outcomes import Refused
from app.shared.request_context import Actor
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork
from easylocker_rules import find_tracking_number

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


class LeftView(BaseModel):
    left: Literal[True] = True


class BuyerLinkView(BaseModel):
    link_token: str = Field(description="Goes into the address the buyer gets. Shown only here.")
    expires_at: datetime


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
