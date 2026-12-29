"""Something is wrong with a parcel: its recipient says so and gets an answer."""

import binascii
from base64 import b64decode
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import AfterValidator, BaseModel, Field

from app.features.buyers.commands.throttle import ReportThrottle
from app.features.buyers.router.parcel import DoneView, OfThePhone, Owned
from app.features.buyers.wiring import report_throttle
from app.features.cases.queries import CaseCard, CaseQueries, KnownCase
from app.features.cases.wiring import (
    LARGEST_FILE,
    LONGEST_WORDS,
    MOST_PHOTOS_AT_ONCE,
    CaseKind,
    CasePartners,
    CaseStatus,
    ClosedBecause,
    EntryKind,
    ProvedBy,
    Told,
    Trouble,
    is_for_the_seller,
    plain,
    telling,
)
from app.shared.errors import ValidationFailed
from app.shared.http.dependencies import RequestModel
from app.shared.http.reads import AnonymousReads
from app.shared.http.views import ReadView
from app.shared.http.writes import AnonymousWrites
from app.shared.uow import UnitOfWork

LONGEST_PHOTO = (LARGEST_FILE + 2) // 3 * 4
PHOTO_BODY = LONGEST_PHOTO + 1024
REPORTS, ADDITIONS = "/my-parcel/reports", "/my-parcel/report/additions"

router = APIRouter(prefix="/my-parcel", tags=["my-parcel"])


def current_partners(request: Request) -> CasePartners:
    partners: CasePartners = request.app.state.case_partners
    return partners


def current_throttle(request: Request) -> ReportThrottle:
    return report_throttle(request.app.state.rate_limiter)


Partners = Annotated[CasePartners, Depends(current_partners)]
Throttle = Annotated[ReportThrottle, Depends(current_throttle)]
TypedWords = Annotated[str, Field(max_length=LONGEST_WORDS), AfterValidator(plain)]
PhotoIds = Annotated[list[UUID], Field(max_length=MOST_PHOTOS_AT_ONCE)]


class SentPhoto(RequestModel):
    photo: str = Field(
        min_length=1,
        max_length=LONGEST_PHOTO,
        repr=False,
        description="Base64 of a JPEG, PNG or WebP of at most 3 MB.",
    )


class KeptPhotoView(BaseModel):
    photo_id: UUID


class SentReport(RequestModel):
    kind: CaseKind
    words: TypedWords = ""
    trouble: Trouble | None = Field(None, description="With `payment_query`, and only then.")
    mpesa_number: str | None = Field(None, pattern=r"^[A-Z0-9]{10}$")
    photo_ids: PhotoIds = Field(default_factory=list)
    seller_may_see: bool = False


class AddedWords(RequestModel):
    words: TypedWords = ""
    photo_ids: PhotoIds = Field(default_factory=list)


class SellerMaySee(RequestModel):
    may_see: bool


class LostSending(RequestModel):
    key: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class BecameView(BaseModel):
    became: Literal["done", "never"] = Field(
        description="`never` is a promise: it is refused however late it still arrives."
    )


class KnownReportView(BaseModel):
    reference: str | None = Field(
        description="For the browser that sent it, and for whoever holds the phone."
    )
    at: datetime
    status: CaseStatus
    due_at: datetime | None
    seller_is_told: bool | None = Field(description="Empty where `reference` is.")


class KnownReportPage(ReadView):
    report: KnownReportView | None = Field(description="The newest that is not closed.")


class ReportEntryView(BaseModel):
    kind: EntryKind
    is_ours: bool
    words: str
    at: datetime
    photos: int


class MyReportView(ReadView):
    reference: str
    kind: CaseKind
    trouble: Trouble | None
    status: CaseStatus
    due_at: datetime | None = Field(
        description="By when a person has read it or answers. When that has passed, say so."
    )
    waits_until: datetime | None = Field(description="Then it goes on without them.")
    has_objected: bool
    seller_is_told: bool = Field(description="That there is a report, and never what they wrote.")
    seller_may_see: bool = Field(description="Also what they wrote and their photos.")
    photos_gone_at: datetime | None = Field(description="We deleted them then.")
    created_at: datetime
    closed_at: datetime | None
    closed_because: ClosedBecause | None
    entries: list[ReportEntryView] = Field(description="The oldest first.")


def _known(case: KnownCase | None, visit_id: UUID, *, holds_the_phone: bool) -> Any:
    if case is None or case.closed_at is not None:
        return {"report": None}
    is_named = holds_the_phone or case.visit_id == visit_id
    return {
        "report": KnownReportView(
            reference=case.reference if is_named else None,
            at=case.created_at,
            status=CaseStatus(case.status),
            due_at=case.due_at,
            seller_is_told=case.is_for_the_seller if is_named else None,
        )
    }


def _report(card: CaseCard) -> dict[str, Any]:
    case = card.case
    gone = [photo.gone_at for entry in card.entries for photo in entry.photos if photo.gone_at]
    named = (
        "reference",
        "kind",
        "trouble",
        "status",
        "due_at",
        "waits_until",
        "has_objected",
        "seller_may_see",
        "created_at",
        "closed_at",
        "closed_because",
    )
    return {
        **{name: getattr(case, name) for name in named},
        "seller_is_told": is_for_the_seller(case.kind, case.trouble),
        "photos_gone_at": max(gone, default=None),
        "entries": [
            ReportEntryView(
                kind=EntryKind(entry.kind),
                is_ours=entry.is_ours,
                words=entry.body,
                at=entry.created_at,
                photos=len(entry.photos),
            )
            for entry in card.entries
        ],
    }


@router.post("/photos", response_model=KeptPhotoView)
def send_a_photo(
    sent: SentPhoto,
    writes: AnonymousWrites,
    opened: Owned,
    partners: Partners,
    throttle: Throttle,
) -> Any:
    """Before the report that names it, which has an hour to come. The picture is built anew, and
    where, when and with what it was taken is left out. 422 `photo_kind`, `photo_large` or
    `photo_broken`."""
    try:
        content = b64decode(sent.photo, validate=True)
    except binascii.Error:
        raise ValidationFailed("This is not base64.", code="photo_broken") from None

    def work(uow: UnitOfWork) -> KeptPhotoView:
        throttle.photo(opened.parcel.id)
        kept = telling(uow, partners).keep_photo(opened.parcel.id, opened.visit.id, content)
        return KeptPhotoView(photo_id=kept)

    return writes.run(work, view=KeptPhotoView, whose=str(opened.visit.id))


@router.get("/reports", response_model=KnownReportPage)
def whether_there_is_a_report(reads: AnonymousReads, opened: Owned) -> Any:
    visit, now = opened.visit, reads.context.now()
    return reads.run(
        lambda session: _known(
            CaseQueries(session).newest(opened.parcel.id),
            visit.id,
            holds_the_phone=visit.holds_the_phone(now),
        ),
        view=KnownReportPage,
    )


@router.post("/reports", response_model=DoneView)
def say_what_is_wrong(
    sent: SentReport,
    writes: AnonymousWrites,
    opened: Owned,
    partners: Partners,
    throttle: Throttle,
) -> Any:
    """409 `report_open` while another one about this parcel is not closed. Reading it again needs
    the phone, because the number and the digits are known to the seller too."""
    told = Told(sent.kind, sent.words, sent.trouble, sent.mpesa_number, sent.seller_may_see)

    def work(uow: UnitOfWork) -> DoneView:
        throttle.report(opened.parcel.id)
        holds = opened.visit.holds_the_phone(uow.context.now())
        proved_by = ProvedBy.PHONE if holds else ProvedBy.DIGITS
        telling(uow, partners).open(
            opened.parcel.id, opened.visit.id, proved_by, told, sent.photo_ids
        )
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.parcel.id))


@router.post("/sendings", response_model=BecameView)
def what_became_of_my_sending(sent: LostSending, writes: AnonymousWrites, opened: Owned) -> Any:
    """For a report or an addition whose answer was lost, by the key it was sent with. Send this
    under a key of its own."""
    whose = str(opened.parcel.id)

    def work(uow: UnitOfWork) -> BecameView:
        done = [writes.give_up(uow, sent.key, path, whose) for path in (REPORTS, ADDITIONS)]
        return BecameView(became="done" if any(done) else "never")

    return writes.run(work, view=BecameView, whose=whose)


@router.get("/report", response_model=MyReportView)
def read_my_report(reads: AnonymousReads, opened: OfThePhone) -> Any:
    """The newest. 404 `no_report` too when only an earlier recipient wrote one."""
    return reads.run(
        lambda session: _report(CaseQueries(session).of_buyer(opened.parcel.id)),
        view=MyReportView,
    )


@router.post("/report/additions", response_model=DoneView)
def add_to_my_report(
    sent: AddedWords,
    writes: AnonymousWrites,
    opened: OfThePhone,
    partners: Partners,
    throttle: Throttle,
) -> Any:
    """The answer to a question of ours too. After an answer of ours it is ours again."""

    def work(uow: UnitOfWork) -> DoneView:
        throttle.words(opened.parcel.id)
        telling(uow, partners).add(opened.parcel.id, opened.visit.id, sent.words, sent.photo_ids)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.parcel.id))


@router.post("/report/settle", response_model=DoneView)
def it_is_settled(writes: AnonymousWrites, opened: OfThePhone, partners: Partners) -> Any:
    def work(uow: UnitOfWork) -> DoneView:
        telling(uow, partners).settle(opened.parcel.id)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.post("/report/disagree", response_model=DoneView)
def i_do_not_agree(
    writes: AnonymousWrites, opened: OfThePhone, partners: Partners, throttle: Throttle
) -> Any:
    """Somebody else of support answers then. 409 `nothing_answered` without an answer."""

    def work(uow: UnitOfWork) -> DoneView:
        throttle.words(opened.parcel.id)
        telling(uow, partners).disagree(opened.parcel.id, opened.visit.id)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))


@router.post("/report/seller-may-see", response_model=DoneView)
def let_the_seller_see(
    sent: SellerMaySee, writes: AnonymousWrites, opened: OfThePhone, partners: Partners
) -> Any:
    """What they wrote and their photos. It can be taken back at any time."""

    def work(uow: UnitOfWork) -> DoneView:
        telling(uow, partners).let_the_seller_see(opened.parcel.id, may_see=sent.may_see)
        return DoneView()

    return writes.run(work, view=DoneView, whose=str(opened.visit.id))
