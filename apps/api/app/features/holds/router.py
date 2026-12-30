from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.holds.commands import AskHandOver, HoldCommands, HoldDecision, PlaceHold
from app.features.holds.domain.hold import (
    Authority,
    Grounds,
    Hold,
    HoldScope,
    HoldStatus,
    HoldStep,
    PaperShown,
    WayOut,
)
from app.features.holds.queries import HoldCard, HoldFilter, HoldState
from app.features.holds.wiring import HoldPartners, hold_commands, hold_queries, show_hold
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/holds", tags=["holds"])

MANAGES = [requires(Permission.HOLDS_MANAGE)]
DECIDES = [requires(Permission.HOLDS_DECIDE)]


def get_partners(request: Request) -> HoldPartners:
    partners: HoldPartners = request.app.state.hold_partners
    return partners


Partners = Annotated[HoldPartners, Depends(get_partners)]
Words = Annotated[str, Field(min_length=2, max_length=200)]
Note = Annotated[
    str,
    Field(
        min_length=5,
        max_length=1000,
        description="What was seen or said. Only staff read it. No phone and no identity number.",
    ),
]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class NewHold(RequestModel):
    scope: HoldScope
    subject_id: UUID | None = Field(
        default=None, description="The parcel, seller or place. Left out for `everything`."
    )
    grounds: Grounds
    note: Note


class Decision(RequestModel):
    version: Version
    note: Note


class HandOverRequest(Decision):
    """Nothing is given to somebody who only says who they are. Ask for a paper, call the station
    on a number you looked up yourself, and make a list of the goods that both sides sign."""

    officer_name: Words
    officer_number: Annotated[str, Field(min_length=2, max_length=40)]
    station: Words
    paper: PaperShown
    paper_number: Annotated[str, Field(min_length=1, max_length=80)] | None = None
    confirmed_by: Words | None = Field(
        default=None, description="Who at the station confirmed it when you called."
    )
    goods_list_reference: Words = Field(description="Where the signed list is kept. Never a link.")
    taken_against_our_will: bool = Field(
        default=False,
        description="They took it without a paper, or before anybody could ask. Nobody has to stop"
        " them. Write down what you know.",
    )
    may_tell: bool = Field(
        description="Whether seller and recipient may know now. If not, they go on seeing a parcel"
        " that does not move, until somebody of operations says that they may."
    )

    def authority(self) -> Authority:
        return Authority(
            officer_name=self.officer_name,
            officer_number=self.officer_number,
            station=self.station,
            paper=self.paper,
            paper_number=self.paper_number,
            confirmed_by=self.confirmed_by,
            goods_list_reference=self.goods_list_reference,
            taken_against_our_will=self.taken_against_our_will,
        )


class HoldItem(BaseModel):
    id: UUID
    version: int
    scope: HoldScope
    subject_id: UUID | None
    subject: str | None = Field(description="A tracking number, or a name.")
    grounds: Grounds
    status: HoldStatus = Field(
        description="`asked` stops nothing yet. `placed` stops one parcel and waits for its second"
        " person. `handed_over`: an authority has it, and nobody was told."
    )
    placed_by: UUID
    placed_by_name: str | None
    created_at: datetime
    in_force_since: datetime | None
    agreed_by: UUID | None
    agreed_by_name: str | None
    due_at: datetime = Field(
        description="By when somebody has to agree, or to look again. Nothing ends by itself."
    )
    way_out: WayOut | None = Field(description="How somebody asked to end it, or how it ended.")
    way_out_asked_by: UUID | None
    way_out_asked_by_name: str | None
    ended_by: UUID | None
    ended_by_name: str | None
    ended_at: datetime | None


class AuthorityView(BaseModel):
    officer_name: str
    officer_number: str
    station: str
    paper: PaperShown
    paper_number: str | None
    confirmed_by: str | None
    goods_list_reference: str
    taken_against_our_will: bool
    may_tell: bool


class NoteView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    step: HoldStep
    at: datetime
    by: UUID
    by_name: str | None
    text: str


class HoldView(HoldItem, ReadView):
    authority: AuthorityView | None
    notes: list[NoteView]


class HoldPage(ReadView):
    items: list[HoldItem]
    next_cursor: str | None


def hold_filter(
    state: HoldState | None = None,
    scope: HoldScope | None = None,
    subject_id: UUID | None = None,
) -> HoldFilter:
    return HoldFilter(state, scope, subject_id)


@router.get("", response_model=HoldPage, dependencies=MANAGES)
def list_holds(
    reads: SignedInReads,
    paging: Paging,
    partners: Partners,
    wanted: Annotated[HoldFilter, Depends(hold_filter)],
    parcel_id: UUID | None = None,
) -> Any:
    """Newest first. `parcel_id` lists every hold that covers this parcel: its own, its seller's,
    that of the place where it lies, and one on everything."""
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> Any:
        queries = hold_queries(session, partners, reads.names_of, now)
        page = queries.page(actor, wanted, paging, now, parcel_id)
        return {"items": [_item(card) for card in page.items], "next_cursor": page.next_cursor}

    return reads.run(found, view=HoldPage)


@router.get("/{hold_id}", response_model=HoldView, dependencies=MANAGES)
def read_hold(hold_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    return reads.run_recorded(
        lambda uow: _whole(show_hold(uow, partners, reads.names_of, hold_id)), view=HoldView
    )


KEPT = Replay.rebuilt(lambda result: {"id": str(result["id"])})
"""What was typed, and the name of an officer, are not kept with the answer."""


@router.post("", status_code=201, response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def place_hold(sent: NewHold, writes: SignedInWrites, partners: Partners) -> Any:
    """One parcel stops at once, and somebody else agrees within hours. A seller, a place or
    everything stops only when somebody of operations agrees. Refused with `already_on_hold`, and
    with `parcel_has_ended` when it has left us."""
    command = PlaceHold(sent.scope, sent.subject_id, sent.grounds, sent.note)
    return _step(writes, partners, lambda it: it.place(command), status_code=201)


@router.post("/{hold_id}/agree", response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def agree_to_hold(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    """The second person. For more than one parcel somebody of operations, with a sign-in of the
    last minutes (`proof_needed`)."""
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.agree(command), hold_id)


@router.post("/{hold_id}/decline", response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def decline_hold(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    """Before anybody agreed. Whoever stopped a parcel does not let it go again alone."""
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.decline(command), hold_id)


@router.post("/{hold_id}/review", response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def review_hold(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    """Somebody looked again and says why it has to stay. It is due again after
    `holds.review_every_hours`."""
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.review(command), hold_id)


@router.post("/{hold_id}/ask-to-lift", response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def ask_to_lift(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.ask_to_lift(command), hold_id)


@router.post("/{hold_id}/ask-to-hand-over", response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def ask_to_hand_over(
    hold_id: UUID, sent: HandOverRequest, writes: SignedInWrites, partners: Partners
) -> Any:
    """One parcel goes to an authority. Refused without a paper and its number (`paper_needed`) and
    when nobody called the station (`station_not_asked`)."""
    command = AskHandOver(hold_id, sent.version, sent.note, sent.authority(), sent.may_tell)
    return _step(writes, partners, lambda it: it.ask_to_hand_over(command), hold_id)


@router.post("/{hold_id}/take-back", response_model=HoldView, dependencies=MANAGES)
@replays(KEPT)
def take_back(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    """Nobody ends it for now. The hold stays."""
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.take_back(command), hold_id)


@router.post("/{hold_id}/agree-way-out", response_model=HoldView, dependencies=DECIDES)
@replays(KEPT)
def agree_way_out(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    """The second person, of operations and with a sign-in of the last minutes. It goes on, or the
    parcel is recorded as with an authority, exactly as it was asked for."""
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.agree_way_out(command), hold_id, deciding=True)


@router.post("/{hold_id}/tell", response_model=HoldView, dependencies=DECIDES)
@replays(KEPT)
def tell(hold_id: UUID, sent: Decision, writes: SignedInWrites, partners: Partners) -> Any:
    """From now on seller and recipient see that an authority has the parcel."""
    command = HoldDecision(hold_id, sent.version, sent.note)
    return _step(writes, partners, lambda it: it.tell(command), hold_id, deciding=True)


def _step(
    writes: Writes,
    partners: HoldPartners,
    take: Callable[[HoldCommands], Hold],
    hold_id: UUID | None = None,
    *,
    deciding: bool = False,
    status_code: int = 200,
) -> Any:
    context = writes.context

    def commands(uow: UnitOfWork) -> HoldCommands:
        return hold_commands(uow, partners, writes.still_hold)

    def permit(uow: UnitOfWork) -> None:
        it = commands(uow)
        it.permit_deciding() if deciding else it.permit()

    def shown(session: Any, wanted: UUID) -> Any:
        queries = hold_queries(session, partners, writes.names_of, context.now())
        return _whole(queries.one(context.actor, wanted))

    latest = None
    if hold_id is not None:
        latest = Latest(Subject("hold", hold_id), lambda session: shown(session, hold_id))
    return writes.run(
        lambda uow: shown(uow.session, take(commands(uow)).id),
        permit=permit,
        view=HoldView,
        status_code=status_code,
        latest=latest,
        reload=lambda uow, kept: shown(uow.session, UUID(kept["id"])),
    )


def _item(card: HoldCard) -> dict[str, Any]:
    row = card.row
    same = (
        "id version scope subject_id grounds status placed_by created_at in_force_since agreed_by"
        " due_at way_out way_out_asked_by ended_by ended_at"
    )
    people = ("placed_by", "agreed_by", "way_out_asked_by", "ended_by")
    return {
        **{name: getattr(row, name) for name in same.split()},
        **{f"{name}_name": card.name_of(getattr(row, name)) for name in people},
        "subject": card.label,
    }


def _whole(card: HoldCard) -> dict[str, Any]:
    taker = {name: getattr(card.row, name) for name in AuthorityView.model_fields}
    return {
        **_item(card),
        "authority": taker if card.row.paper else None,
        "notes": card.notes,
    }
