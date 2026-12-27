import hmac
from datetime import datetime, timedelta
from functools import partial
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.messages.commands.choosing import Proof
from app.features.messages.domain.failure import Failure, Unsent
from app.features.messages.domain.kinds import Kind, Language
from app.features.messages.domain.message import AttemptStatus, MessageStatus
from app.features.messages.wiring import (
    MessageDesk,
    MessagePartners,
    UnreadableReport,
    choose,
    contact_now,
    show_messages,
    show_messages_of_parcel,
    show_sent,
    summary,
    take_report,
)
from app.shared.access import Permission
from app.shared.errors import NotFound, TooLarge, ValidationFailed
from app.shared.http.access import called_by_a_provider, open_to_everyone, requires
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import Paging, RawBody, RequestModel
from app.shared.http.reads import AnonymousReads, SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import AnonymousWrites, EventIntake, event_intake_from
from app.shared.limits import Limit, RateLimiter, count_attempt
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["messages"])

LARGEST_REPORT = 128 * 1024
REPORTS = Limit("messages.reports", 6000, timedelta(minutes=1))
STRANGERS = Limit("messages.reports_from_strangers", 60, timedelta(minutes=10))
LONGEST_SUMMARY = 24 * 31


def current_desk(request: Request) -> MessageDesk:
    desk: MessageDesk = request.app.state.message_desk
    return desk


def current_partners(request: Request) -> MessagePartners:
    partners: MessagePartners = request.app.state.message_partners
    return partners


def current_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


Desk = Annotated[MessageDesk, Depends(current_desk)]
Partners = Annotated[MessagePartners, Depends(current_partners)]
Limiter = Annotated[RateLimiter, Depends(current_limiter)]


class AttemptItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    status: AttemptStatus
    because: Failure | None
    number_ends_in: str | None = Field(description="The last two digits of the number it went to.")
    parts: int | None
    started_at: datetime
    answered_at: datetime | None
    reported_at: datetime | None


class MessageItem(BaseModel):
    """`text` is empty when the message holds a code: nobody is shown one here."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: Kind
    parcel_id: UUID | None
    audience: str = Field(description="recipient, or person for somebody with an account.")
    language: Language
    template_version: int | None
    status: MessageStatus
    unsent: Unsent | None = Field(description="Why nothing was sent, or nothing more.")
    text: str | None
    created_at: datetime
    not_before: datetime
    delivered_at: datetime | None
    attempts: list[AttemptItem]


class MessagePage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[MessageItem]
    next_cursor: str | None


class RouteItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    handed_over: int
    delivered: int
    not_delivered: int
    no_report: int
    refused: int
    is_resting: bool
    is_distrusted: bool = Field(description="Few of its messages arrive, so it goes last.")
    because: Failure | None


class SummaryView(ReadView):
    """For the morning page. `slow` counts the messages that were not there within ten minutes,
    out of the `judged` ones that are older than that."""

    model_config = ConfigDict(from_attributes=True)

    since: datetime
    asked_for: int
    delivered: int
    not_delivered: int
    unknown: int
    waiting: int
    judged: int
    slow: int
    nothing_gets_out_since: datetime | None
    has_a_provider: bool = Field(
        description="False when this server was given none: then nothing is sent and no report is"
        " taken."
    )
    support_phone_is_set: bool
    routes: list[RouteItem]


@router.get(
    "/parcels/{parcel_id}/messages",
    response_model=MessagePage,
    dependencies=[requires(Permission.MESSAGES_READ)],
)
def list_messages_of_parcel(
    parcel_id: UUID, reads: SignedInReads, partners: Partners, paging: Paging
) -> Any:
    """What was sent about a parcel, the newest first."""
    return reads.run_recorded(
        lambda uow: show_messages_of_parcel(uow, partners, parcel_id, paging), view=MessagePage
    )


@router.get(
    "/messages",
    response_model=MessagePage,
    dependencies=[requires(Permission.MESSAGES_READ)],
)
def list_messages(
    reads: SignedInReads,
    paging: Paging,
    status: MessageStatus | None = None,
    kind: Kind | None = None,
) -> Any:
    return reads.run_recorded(
        lambda uow: show_messages(uow, status, kind, paging), view=MessagePage
    )


@router.get(
    "/messages/summary",
    response_model=SummaryView,
    dependencies=[requires(Permission.MESSAGES_READ)],
)
def summarise_messages(
    reads: SignedInReads,
    desk: Desk,
    hours: Annotated[int, Query(ge=1, le=LONGEST_SUMMARY)] = 24,
) -> Any:
    now = reads.context.now()
    names = [provider.name for provider in desk.providers]

    def load(session: Any) -> Any:
        found = summary(session, reads.context.actor, now - timedelta(hours=hours), now, names)
        is_set = contact_now(session, now).phone is not None
        return {**vars(found), "has_a_provider": bool(names), "support_phone_is_set": is_set}

    return reads.run(load, view=SummaryView)


class ReportTaken(BaseModel):
    taken: int = Field(description="How many reports were read. Those we knew count as well.")


def reporting_provider(
    provider: Annotated[str, Path(max_length=40)],
    secret: Annotated[str, Path(max_length=128)],
    desk: Desk,
    limiter: Limiter,
    address: CurrentAddress,
) -> Actor:
    """An unknown provider and a wrong secret get the same answer."""
    known, expected = desk.provider(provider), desk.report_secret
    given = secret.encode()
    if known is None or expected is None or not hmac.compare_digest(given, expected.encode()):
        count_attempt(limiter, STRANGERS, address.neighbourhood)
        raise NotFound
    count_attempt(limiter, REPORTS, known.name)
    return Actor.provider(known.name)


@router.post(
    "/message-reports/{provider}/{secret}",
    response_model=ReportTaken,
    dependencies=[called_by_a_provider()],
    include_in_schema=False,
)
def take_reports(
    provider: str,
    intake: Annotated[EventIntake, Depends(event_intake_from(reporting_provider))],
    desk: Desk,
    body: RawBody,
    x_hub_signature: Annotated[str | None, Header(max_length=200)] = None,
) -> Any:
    """A provider says what became of messages. All that a report can do is to end the wait for one
    or to have the same message sent once more, within the limit for that message."""
    if len(body) > LARGEST_REPORT:
        raise TooLarge
    known = desk.provider(provider)
    if known is None:
        raise NotFound
    try:
        reports = known.read(body, x_hub_signature)
    except UnreadableReport:
        raise ValidationFailed("This is not a report we can read.") from None
    for report in reports:
        intake.apply(partial(take_report, provider=provider, report=report))
    return intake.answer({"taken": len(reports)}, view=ReportTaken)


class OwnParcel(RequestModel):
    """What a recipient without an account knows: the number in our message and the end of the
    phone number it came to."""

    tracking_number: Annotated[str, Field(min_length=13, max_length=20)]
    phone_ends_in: Annotated[str, Field(pattern=r"^[0-9]{4}$")]


class SentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: Kind
    sent_at: datetime


class SentMessages(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[SentItem]


@router.post(
    "/recipient/sent-messages",
    response_model=SentMessages,
    dependencies=[open_to_everyone()],
)
def list_sent_to_me(
    sent: OwnParcel,
    writes: AnonymousWrites,
    partners: Partners,
    limiter: Limiter,
    address: CurrentAddress,
) -> Any:
    """For "is this SMS real?": when we wrote about this parcel and what kind of message it was.
    Never what it said. At most the last twenty."""
    proof = Proof(sent.tracking_number, sent.phone_ends_in, address)
    return writes.run(lambda uow: show_sent(uow, partners, limiter, proof), view=SentMessages)


class PreferenceRequest(OwnParcel):
    language: Language
    stopped: Annotated[list[Kind], Field(max_length=10)] = Field(
        default_factory=list,
        description="coming, last_day and late can be stopped. What is needed to get the parcel"
        " is sent all the same.",
    )


class PreferenceChosen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language: Language
    stopped: list[Kind]


@router.put(
    "/recipient/message-preferences",
    response_model=PreferenceChosen,
    dependencies=[open_to_everyone()],
)
def choose_messages(
    sent: PreferenceRequest,
    writes: AnonymousWrites,
    partners: Partners,
    limiter: Limiter,
    address: CurrentAddress,
) -> Any:
    """For every later message to the number of this parcel."""
    proof = Proof(sent.tracking_number, sent.phone_ends_in, address)

    def work(uow: UnitOfWork) -> Any:
        chosen = choose(uow, partners, limiter, proof, sent.language, sent.stopped)
        return {"language": chosen.language, "stopped": sorted(chosen.stopped)}

    return writes.run(work, view=PreferenceChosen)


class ContactView(ReadView):
    support_phone: str | None = Field(description="Empty until a number has been chosen.")
    opens_hour: int
    closes_hour: int
    sender_names: list[str] = Field(description="The names our messages come from.")


@router.get(
    "/recipient/contact",
    response_model=ContactView,
    dependencies=[open_to_everyone()],
)
def show_contact(reads: AnonymousReads, desk: Desk) -> Any:
    """How to reach us, for every page a recipient sees."""

    def load(session: Any) -> Any:
        contact = contact_now(session, reads.context.now())
        return {
            "support_phone": contact.phone,
            "opens_hour": contact.opens_hour,
            "closes_hour": contact.closes_hour,
            "sender_names": list(desk.sender_names),
        }

    return reads.run(load, view=ContactView)
