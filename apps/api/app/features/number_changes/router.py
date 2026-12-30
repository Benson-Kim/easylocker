from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.number_changes.commands.changing import DecideChange, StartChange, WriteChange
from app.features.number_changes.domain.change import Because, ChangeStatus, Side
from app.features.number_changes.wiring import (
    NumberChangePartners,
    changing,
    number_change_queries,
    show_both_numbers,
)
from app.shared.access import Permission
from app.shared.errors import ValidationFailed
from app.shared.http.access import requires
from app.shared.http.dependencies import RequestModel
from app.shared.http.looks import COUNTED_NUMBER
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork
from easylocker_rules import normalise_phone

router = APIRouter(tags=["recipient-phone-changes"])
COUNTRY = "KE"

Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Words = Annotated[str, Field(min_length=3, max_length=1000, pattern=r"\S")]
TypedPhone = Annotated[str, Field(min_length=7, max_length=24)]


def get_partners(request: Request) -> NumberChangePartners:
    partners: NumberChangePartners = request.app.state.number_change_partners
    return partners


Partners = Annotated[NumberChangePartners, Depends(get_partners)]
READS = [requires(Permission.PARCELS_READ)]
DECIDES = [requires(Permission.RECIPIENT_PHONES_CHANGE)]
ANSWERS = [requires(Permission.PARCELS_BOOK)]


class NewNumber(RequestModel):
    """The same number typed twice."""

    number: TypedPhone
    confirmation: TypedPhone

    def e164(self) -> str:
        first = normalise_phone(self.number, COUNTRY)
        if first is None:
            raise ValidationFailed("The phone number is not valid.", code="invalid_phone")
        if first != normalise_phone(self.confirmation, COUNTRY):
            raise ValidationFailed(
                "The two phone numbers are not the same.", code="phone_not_confirmed"
            )
        return first


class NewChange(RequestModel):
    phone: NewNumber
    because: Because
    evidence: Words = Field(
        description="What this rests on: who said it, and how you know them. No numbers or codes."
    )


class ChangeStarted(RequestModel):
    version: Version
    approval_id: UUID = Field(description="Of kind `change_recipient_phone`, about this change.")


class SellerAnswer(RequestModel):
    version: Version
    agrees: bool


class ChangeStopped(RequestModel):
    version: Version
    note: Words = Field(description="Who says that it is not right.")


class ChangeDecided(RequestModel):
    version: Version
    stands: bool = Field(description="False keeps the number that the parcel had.")
    note: Words


class BesidesView(BaseModel):
    """Others like it, for whoever agrees. The last two look back 30 days."""

    model_config = ConfigDict(from_attributes=True)

    of_this_parcel: int
    written_by_this_person: int
    to_this_number: int


class NumberChangeItem(BaseModel):
    """It never holds a number. A seller gets no names or notes of our people."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    parcel_id: UUID
    because: Because
    evidence: str | None
    by_seller: bool = Field(description="Asked by the seller, whose yes it is as well.")
    written_by: UUID | None
    written_by_name: str | None
    status: ChangeStatus = Field(
        description="`written` changes nothing yet. No code opens the parcel while it is `waiting`"
        " or `objected`. `done` when the parcel has the number, `withdrawn` when it keeps the one"
        " it had, `overtaken` when it ended or went back first."
    )
    created_at: datetime
    seller_agreed_at: datetime | None
    started_at: datetime | None
    takes_effect_at: datetime | None = Field(
        description="Up to 24 hours later when the phone it had is off, so that it can hear of it."
    )
    first_person_name: str | None
    second_person_name: str | None
    objected_by: Side | None
    objected_at: datetime | None
    decided_at: datetime | None
    decided_by_name: str | None
    note: str | None
    ended_at: datetime | None
    alone: bool = Field(description="The seller corrected it before the parcel left, as we knew.")
    late_at: datetime | None = Field(
        description="When a record came that the parcel had left before that. No code opens it"
        " until two of our staff agree, or somebody stops the change."
    )
    besides: BesidesView | None = Field(description="Only for one, and only for our own staff.")


class NumberChangeView(NumberChangeItem, ReadView):
    pass


class NumberChangeList(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[NumberChangeItem] = Field(description="Newest first, at most 50.")


class BothNumbersView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    now: str
    asked_for: str


def _run(
    change_id: UUID, writes: SignedInWrites, partners: NumberChangePartners, step: Any, permit: Any
) -> Any:
    actor, now = writes.context.actor, writes.context.now()

    def work(uow: UnitOfWork) -> Any:
        step(changing(uow, partners))
        return number_change_queries(uow.session, writes.names_of, now).one(actor, change_id)

    return writes.run(
        work,
        permit=lambda uow: permit(changing(uow, partners)),
        view=NumberChangeView,
        latest=Latest(
            Subject("recipient_phone_change", change_id),
            lambda db: number_change_queries(db, writes.names_of, now).one(actor, change_id),
        ),
    )


@router.post(
    "/parcels/{parcel_id}/recipient-phone-changes",
    status_code=201,
    response_model=NumberChangeView,
    dependencies=READS,
)
def ask_for_another_number(
    parcel_id: UUID, sent: NewChange, writes: SignedInWrites, partners: Partners
) -> Any:
    """For a parcel that has left its seller. Before that the seller corrects it alone. Nothing
    changes yet: the seller has to say yes in their own account, unless they are the one who asks,
    and two people of our staff agree to exactly this."""
    actor, now = writes.context.actor, writes.context.now()
    command = WriteChange(parcel_id, sent.phone.e164(), sent.because, sent.evidence)
    return writes.run(
        lambda uow: number_change_queries(uow.session, writes.names_of, now).one(
            actor, changing(uow, partners).write(command)
        ),
        permit=lambda uow: changing(uow, partners).permit_asking(),
        view=NumberChangeView,
        status_code=201,
    )


@router.get(
    "/parcels/{parcel_id}/recipient-phone-changes",
    response_model=NumberChangeList,
    dependencies=READS,
)
def list_changes_of_a_number(parcel_id: UUID, reads: SignedInReads) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: {
            "items": number_change_queries(db, reads.names_of, now).of_parcel(actor, parcel_id)
        },
        view=NumberChangeList,
    )


@router.get(
    "/parcels/{parcel_id}/recipient-phone-changes/{change_id}/numbers",
    response_model=BothNumbersView,
    dependencies=[*DECIDES, COUNTED_NUMBER],
)
def read_both_numbers(parcel_id: UUID, change_id: UUID, reads: SignedInReads) -> Any:
    """Ask for them only to call. Each one is written down with who saw it, and counts."""
    return reads.run_recorded(
        lambda uow: show_both_numbers(uow, parcel_id, change_id), view=BothNumbersView
    )


@router.get(
    "/recipient-phone-changes/{change_id}", response_model=NumberChangeView, dependencies=READS
)
def read_change_of_a_number(change_id: UUID, reads: SignedInReads) -> Any:
    """Read it before you agree to it."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: number_change_queries(db, reads.names_of, now).one(actor, change_id),
        view=NumberChangeView,
    )


@router.post(
    "/recipient-phone-changes/{change_id}/seller-answer",
    response_model=NumberChangeView,
    dependencies=ANSWERS,
)
def answer_as_the_seller(
    change_id: UUID, sent: SellerAnswer, writes: SignedInWrites, partners: Partners
) -> Any:
    """Yes only while it is `written`. No stops it at any time before it takes effect."""
    return _run(
        change_id,
        writes,
        partners,
        lambda commands: commands.seller_answers(change_id, sent.version, agrees=sent.agrees),
        lambda commands: commands.permit_the_seller(),
    )


@router.post(
    "/recipient-phone-changes/{change_id}/start",
    response_model=NumberChangeView,
    dependencies=DECIDES,
)
def start_a_change(
    change_id: UUID, sent: ChangeStarted, writes: SignedInWrites, partners: Partners
) -> Any:
    """The code stops now, and the phone it had is told. The new number gets a code of its own at
    `takes_effect_at`. Nobody can shorten that. 409 `seller_must_agree` or `approval_needed`."""
    command = StartChange(change_id, sent.version, sent.approval_id)
    return _run(
        change_id,
        writes,
        partners,
        lambda commands: commands.start(command),
        lambda commands: commands.permit_deciding(),
    )


@router.post(
    "/recipient-phone-changes/{change_id}/stop",
    response_model=NumberChangeView,
    dependencies=DECIDES,
)
def stop_a_change(
    change_id: UUID, sent: ChangeStopped, writes: SignedInWrites, partners: Partners
) -> Any:
    """When somebody calls and says that it is not right. One person is enough. Once it has started
    a third person decides."""
    return _run(
        change_id,
        writes,
        partners,
        lambda commands: commands.stop(change_id, sent.version, sent.note),
        lambda commands: commands.permit_deciding(),
    )


@router.post(
    "/recipient-phone-changes/{change_id}/decide",
    response_model=NumberChangeView,
    dependencies=DECIDES,
)
def decide_about_an_objection(
    change_id: UUID, sent: ChangeDecided, writes: SignedInWrites, partners: Partners
) -> Any:
    """403 `third_person_needed` for the two who agreed and for whoever wrote it."""
    command = DecideChange(change_id, sent.version, sent.stands, sent.note)
    return _run(
        change_id,
        writes,
        partners,
        lambda commands: commands.decide(command),
        lambda commands: commands.permit_deciding(),
    )
