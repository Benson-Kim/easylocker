"""What support does with the reports of buyers, and what a seller learns of them."""

from base64 import b64encode
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.features.cases.domain.case import (
    LONGEST_WORDS,
    CaseKind,
    CaseStatus,
    ClosedBecause,
    EntryKind,
    ProvedBy,
    Trouble,
    plain,
)
from app.features.cases.queries import CaseFilter, CaseQueries, ShownPhoto
from app.features.cases.wiring import CasePartners, answering
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["cases"])

READS = [requires(Permission.CASES_READ)]
ANSWERS = [requires(Permission.CASES_ANSWER)]
SELLERS = [requires(Permission.PARCELS_READ)]


def current_partners(request: Request) -> CasePartners:
    partners: CasePartners = request.app.state.case_partners
    return partners


Partners = Annotated[CasePartners, Depends(current_partners)]


class CaseItem(BaseModel):
    """Without what anybody wrote, so a list tells nothing private."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    reference: str
    parcel_id: UUID
    kind: CaseKind
    trouble: Trouble | None
    status: CaseStatus
    has_objected: bool = Field(description="They did not agree with an answer of ours.")
    created_at: datetime
    updated_at: datetime
    due_at: datetime | None = Field(description="By when a person has to have read it.")
    waits_until: datetime | None = Field(description="Then it goes on without the buyer.")


class CasePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[CaseItem]
    next_cursor: str | None


class PhotoView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    width: int
    height: int
    gone_at: datetime | None = Field(description="It was deleted then.")


class CaseEntryView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: EntryKind
    is_ours: bool
    body: str = Field(description="As they typed it. Show it as text and never as a link.")
    author_name: str | None
    created_at: datetime
    photos: list[PhotoView]


class CaseView(CaseItem, ReadView):
    mpesa_number: str | None = Field(description="Of the M-Pesa message, as the buyer typed it.")
    proved_by: ProvedBy = Field(
        description="`digits` are known to more people than the recipient, `phone` is a code we"
        " sent to it."
    )
    seller_may_see: bool = Field(description="The buyer agreed that the seller sees all of it.")
    reader_has_changed: bool = Field(
        description="The parcel has another number since, so nobody reads what is written here."
    )
    closed_at: datetime | None
    closed_because: ClosedBecause | None
    entries: list[CaseEntryView]


class PhotoContentView(ReadView):
    media_type: Literal["image/jpeg", "image/png", "image/webp"]
    content: str = Field(description="Base64. We built the picture anew, without its position.")


class SellersCaseView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reference: str
    kind: CaseKind
    trouble: Trouble | None
    status: CaseStatus
    created_at: datetime
    closed_at: datetime | None
    seller_may_see: bool = Field(
        description="When false the buyer did not agree that you see what they wrote."
    )
    entries: list[CaseEntryView]


class SellersCasePage(ReadView):
    case: SellersCaseView | None = Field(
        description="Empty also when there is one that is not for the seller to answer."
    )


def _something(text: str) -> str:
    cleaned = plain(text)
    if not cleaned:
        raise ValueError("write something")
    return cleaned


class Words(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
    text: Annotated[str, Field(min_length=1, max_length=LONGEST_WORDS), AfterValidator(_something)]


ONLY_ITS_ID = Replay.rebuilt(lambda found: {"case_id": str(found.id)})
"""What somebody wrote is kept in one place, not in the record of the request too."""


def _photo(shown: ShownPhoto) -> dict[str, Any]:
    return {"media_type": shown.media_type, "content": b64encode(shown.content).decode()}


@router.get("/cases", response_model=CasePage, dependencies=READS)
def list_cases(
    reads: SignedInReads,
    paging: Paging,
    status: CaseStatus | None = None,
    kind: CaseKind | None = None,
    parcel_id: UUID | None = None,
    reference: Annotated[str | None, Query(max_length=20)] = None,
) -> Any:
    """The oldest first. `reference` is what the buyer reads out, with or without the space."""
    asked = "".join(reference.split()).upper() if reference is not None else None
    wanted = CaseFilter(status, kind, parcel_id, asked)
    return reads.run(
        lambda db: CaseQueries(db).page(reads.context.actor, wanted, paging), view=CasePage
    )


@router.get("/cases/{case_id}", response_model=CaseView, dependencies=READS)
def read_case(case_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    """It is written down who looked, and the buyer sees that a person has read it."""

    def load(uow: UnitOfWork) -> Any:
        answering(uow, partners).looked_at(case_id)
        return CaseQueries(uow.session, reads.names_of).for_support(reads.context.actor, case_id)

    return reads.run_recorded(load, view=CaseView)


@router.get(
    "/cases/{case_id}/photos/{photo_id}", response_model=PhotoContentView, dependencies=READS
)
def see_photo_of_case(
    case_id: UUID, photo_id: UUID, reads: SignedInReads, partners: Partners
) -> Any:
    """Ask for it when somebody pressed on it, because it is written down who looked."""

    def load(uow: UnitOfWork) -> Any:
        found = CaseQueries(uow.session).photo(case_id, photo_id)
        answering(uow, partners).looked_at_photo(case_id, photo_id)
        return _photo(found)

    return reads.run_recorded(load, view=PhotoContentView)


@router.post("/cases/{case_id}/question", response_model=CaseView, dependencies=ANSWERS)
@replays(ONLY_ITS_ID)
def ask_the_buyer(case_id: UUID, sent: Words, writes: SignedInWrites, partners: Partners) -> Any:
    return _say(case_id, writes, partners, lambda it: it.ask(case_id, sent.version, sent.text))


@router.post("/cases/{case_id}/answer", response_model=CaseView, dependencies=ANSWERS)
@replays(ONLY_ITS_ID)
def answer_the_buyer(case_id: UUID, sent: Words, writes: SignedInWrites, partners: Partners) -> Any:
    """After the buyer disagreed, 403 `second_person_needed` for whoever answered before."""
    return _say(case_id, writes, partners, lambda it: it.answer(case_id, sent.version, sent.text))


def _say(case_id: UUID, writes: SignedInWrites, partners: CasePartners, step: Any) -> Any:
    actor = writes.context.actor

    def load(session: Any) -> Any:
        return CaseQueries(session, writes.names_of).for_support(actor, case_id)

    def work(uow: UnitOfWork) -> Any:
        step(answering(uow, partners))
        return load(uow.session)

    return writes.run(
        work,
        permit=lambda uow: answering(uow, partners).permit(),
        view=CaseView,
        latest=Latest(Subject("case", case_id), load),
        reload=lambda uow, _: load(uow.session),
    )


@router.get("/parcels/{parcel_id}/case", response_model=SellersCasePage, dependencies=SELLERS)
def read_what_the_buyer_reported(parcel_id: UUID, reads: SignedInReads) -> Any:
    return reads.run(
        lambda db: {"case": CaseQueries(db).for_seller(reads.context.actor, parcel_id)},
        view=SellersCasePage,
    )


@router.get(
    "/parcels/{parcel_id}/case/photos/{photo_id}",
    response_model=PhotoContentView,
    dependencies=SELLERS,
)
def see_photo_the_buyer_shows(parcel_id: UUID, photo_id: UUID, reads: SignedInReads) -> Any:
    """Only while the buyer agrees that the seller sees it."""
    return reads.run(
        lambda db: _photo(
            CaseQueries(db).photo_for_seller(reads.context.actor, parcel_id, photo_id)
        ),
        view=PhotoContentView,
    )
