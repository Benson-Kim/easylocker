from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.visits.commands import DecideVisit
from app.features.visits.domain import Pay, Tries
from app.features.visits.queries import VisitFilter
from app.features.visits.wiring import VisitPartners, deciding, visit_queries, visit_terms
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork
from easylocker_rules.visit import Missing, VisitReason

router = APIRouter(tags=["visits"])


def get_partners(request: Request) -> VisitPartners:
    partners: VisitPartners = request.app.state.visit_partners
    return partners


Partners = Annotated[VisitPartners, Depends(get_partners)]


class Evidence(BaseModel):
    kind: Literal["PHOTO", "SIGNATURE"]
    sha256: str


class VisitItem(BaseModel):
    """What a rider's phone told of a stop where nobody took the parcel. Times, wait, calls and
    distance are as the phone said, unless the server could measure the distance itself."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    parcel_id: UUID
    visit_id: UUID | None = Field(
        description="The same for every parcel of one stop. Null from an earlier app."
    )
    reason: VisitReason
    left_because: Literal["RAIN", "LATE", "OTHER"] | None
    arrived_at: datetime | None = Field(
        description="Null when the phone's clock said something that cannot be true."
    )
    ended_at: datetime
    created_at: datetime = Field(description="When the server heard of it.")
    waited_ms: int | None
    calls: int | None
    call_results: list[Literal["CONNECTED", "NO_ANSWER", "OFF", "DIALLER"]] = Field(
        description="What the rider said about each call. The app only opens the dialler."
    )
    distance_m: int | None = Field(description="From the place on the map. Null when not known.")
    accuracy_m: int | None
    evidence: list[Evidence]
    tries: Tries = Field(
        description="`USED` and `KEPT` count for themselves. `SAME_VISIT` came right after"
        " another. `NOT_COUNTED` was no visit to a door, or came after the end."
    )
    rider_id: UUID | None = Field(description="Not shown to the seller.")
    pay: Pay | None = Field(
        description="`LOOK` waits for a person. `WITH_ANOTHER` is paid with a visit for the same"
        " parcel just before or after it, `WITH_STOP` with another parcel of the same stop. Not"
        " shown to the seller. Never an amount."
    )
    paid_with: UUID | None = Field(description="The visit that is paid for this one too.")
    missing: list[Missing | Literal["HANDED_ON", "ONE_STOP"]] | None = Field(
        description="Why it is not simply due. `HANDED_ON`: somebody else had the parcel by then."
        " `ONE_STOP`: another visit of the same rider at the same time is paid already, and nobody"
        " can tell from a map whether both were one stop."
    )
    decided_at: datetime | None
    decided_because: str | None


class VisitView(VisitItem, ReadView):
    pass


class VisitPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[VisitItem]
    next_cursor: str | None


class VisitTermsView(ReadView):
    """What a rider does before they leave, so that nobody has to ask afterwards."""

    model_config = ConfigDict(from_attributes=True)

    wait_ms: int
    calls: int
    seller_answer_ms: int
    near_m: int


class VisitDecision(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
    pay: Literal["DUE", "NOT_DUE"]
    was_there: bool = Field(
        default=True, description="False gives the recipient the try back. It is then not paid."
    )
    reason: Annotated[str, Field(min_length=3, max_length=1000, pattern=r"\S")]


CAN_READ = [requires(Permission.VISITS_READ)]


@router.get("/visits", response_model=VisitPage, dependencies=CAN_READ)
def list_visits(
    reads: SignedInReads, paging: Paging, parcel_id: UUID | None = None, pay: Pay | None = None
) -> Any:
    """A rider's own, those of a carrier's riders, those to a seller's buyers, or all."""
    actor, wanted = reads.context.actor, VisitFilter(parcel_id, pay)
    return reads.run(
        lambda session: visit_queries(session).page(actor, wanted, paging), view=VisitPage
    )


@router.get("/visits/{visit_id}", response_model=VisitView, dependencies=CAN_READ)
def read_visit(visit_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(lambda session: visit_queries(session).one(actor, visit_id), view=VisitView)


@router.get("/visit-terms", response_model=VisitTermsView, dependencies=CAN_READ)
def read_visit_terms(reads: SignedInReads) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(lambda session: visit_terms(session, actor, now), view=VisitTermsView)


@router.post(
    "/visits/{visit_id}/decide",
    response_model=VisitView,
    dependencies=[requires(Permission.VISITS_DECIDE)],
)
def decide_visit(
    visit_id: UUID, sent: VisitDecision, writes: SignedInWrites, partners: Partners
) -> Any:
    """For a visit that the phone could not settle, or one that somebody says never happened. It
    can be decided again, until a try was given back."""
    actor = writes.context.actor
    command = DecideVisit(visit_id, sent.version, sent.pay == "DUE", sent.was_there, sent.reason)

    def decide(uow: UnitOfWork) -> Any:
        deciding(uow, partners).decide(command)
        return visit_queries(uow.session).one(actor, visit_id)

    return writes.run(
        decide,
        permit=lambda uow: deciding(uow, partners).permit(),
        view=VisitView,
        latest=Latest(
            Subject("visit", visit_id), lambda session: visit_queries(session).one(actor, visit_id)
        ),
    )
