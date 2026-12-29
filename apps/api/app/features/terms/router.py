from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.features.terms.commands import AcceptTerms, TermsDecision, WriteTerms
from app.features.terms.domain.terms import Language, TermsStatus, TermsText
from app.features.terms.queries import AcceptanceCard, TermsCard
from app.features.terms.wiring import terms_commands, terms_queries
from app.shared.access import Permission
from app.shared.http.access import for_anyone_signed_in, open_to_everyone, requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import AnonymousReads, SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.standing import NamesOf
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["terms"])

MANAGES = [requires(Permission.TERMS_MANAGE)]
KEPT = Replay.rebuilt(lambda result: {"id": str(result["id"])})

WholeText = Annotated[str, Field(min_length=1, max_length=60_000)]


class TermsShownView(ReadView):
    """`text` is plain text: show it as it is, and never as HTML. Send `digest` back to agree."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: int
    starts_at: datetime
    language: Language
    text: str
    what_changed: str
    digest: str


class StandingView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    in_force: UUID | None = Field(description="Empty while there are none, and nobody can book.")
    agreed: bool
    coming: UUID | None = Field(description="These come next, and can be agreed to already.")
    starts_at: datetime | None
    agreed_to_coming: bool


class NewTerms(RequestModel):
    text_en: WholeText
    text_sw: WholeText
    what_changed: Annotated[str, Field(min_length=1, max_length=1000)]
    approved_reference: Annotated[str, Field(min_length=1, max_length=300)] = Field(
        description="Where the approval of this text is kept, and by whom it was given."
    )
    starts_at: AwareDatetime | None = Field(
        default=None, description="Left out: as soon as the notice to sellers allows."
    )


class TermsVersion(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class Agreement(RequestModel):
    language: Language
    digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class AgreedView(ReadView):
    terms_id: UUID
    agreed: bool


class TermsItem(BaseModel):
    id: UUID
    version: int
    status: TermsStatus
    number: int | None
    what_changed: str
    created_at: datetime
    written_by_name: str | None
    wanted_start: datetime | None
    starts_at: datetime | None
    published_by_name: str | None
    published_at: datetime | None
    withdrawn_at: datetime | None


class TermsView(TermsItem, ReadView):
    text_en: str
    text_sw: str
    approved_reference: str


class TermsPage(ReadView):
    items: list[TermsItem]
    next_cursor: str | None


class AcceptanceItem(BaseModel):
    terms_id: UUID
    number: int
    organisation_id: UUID
    accepted_by: UUID
    language: Language
    digest: str
    created_at: datetime


class AcceptancePage(ReadView):
    items: list[AcceptanceItem]
    next_cursor: str | None


@router.get("/terms/in-force", response_model=TermsShownView, dependencies=[open_to_everyone()])
def read_terms_in_force(reads: AnonymousReads, language: Language = Language.ENGLISH) -> Any:
    """What a seller agrees to. `terms_missing` while there are none."""
    now = reads.context.now()
    return reads.run(
        lambda session: terms_queries(session, now).shown(language, next_ones=False),
        view=TermsShownView,
    )


@router.get("/terms/coming", response_model=TermsShownView, dependencies=[open_to_everyone()])
def read_terms_that_come_next(reads: AnonymousReads, language: Language = Language.ENGLISH) -> Any:
    now = reads.context.now()
    return reads.run(
        lambda session: terms_queries(session, now).shown(language, next_ones=True),
        view=TermsShownView,
    )


@router.get("/terms/standing", response_model=StandingView, dependencies=[for_anyone_signed_in()])
def read_own_standing(reads: SignedInReads) -> Any:
    """Whether the seller this person works for has agreed."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(lambda session: terms_queries(session, now).standing(actor), view=StandingView)


@router.get(
    "/terms/acceptances",
    response_model=AcceptancePage,
    dependencies=[requires(Permission.PARCELS_READ)],
)
def list_acceptances(
    reads: SignedInReads, paging: Paging, organisation_id: UUID | None = None
) -> Any:
    """What a seller agreed to, newest first. A seller reads its own."""
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> Any:
        cards, after = terms_queries(session, now).acceptances(actor, organisation_id, paging)
        return {"items": [_acceptance(card) for card in cards], "next_cursor": after}

    return reads.run(found, view=AcceptancePage)


@router.get(
    "/terms/published/{terms_id}",
    response_model=TermsShownView,
    dependencies=[open_to_everyone()],
)
def read_published_terms(
    terms_id: UUID, reads: AnonymousReads, language: Language = Language.ENGLISH
) -> Any:
    """Also a text that others have replaced."""
    now = reads.context.now()
    return reads.run(
        lambda session: terms_queries(session, now).published(terms_id, language),
        view=TermsShownView,
    )


@router.post(
    "/terms/{terms_id}/agree",
    response_model=AgreedView,
    dependencies=[requires(Permission.ORGANISATIONS_UPDATE)],
)
def agree_to_terms(terms_id: UUID, sent: Agreement, writes: SignedInWrites) -> Any:
    """For an administrator of a seller. `other_text` when the digest is not that of these terms,
    and `terms_replaced` when others are in force."""
    command = AcceptTerms(terms_id, sent.language, sent.digest)

    def work(uow: UnitOfWork) -> Any:
        terms_commands(uow).accept(command)
        return {"terms_id": terms_id, "agreed": True}

    return writes.run(
        work, permit=lambda uow: terms_commands(uow).permit_accepting(), view=AgreedView
    )


@router.get("/terms", response_model=TermsPage, dependencies=[requires(Permission.TERMS_READ)])
def list_terms(reads: SignedInReads, paging: Paging) -> Any:
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> Any:
        cards, after = terms_queries(session, now).page(actor, paging, reads.names_of)
        return {"items": [_item(card) for card in cards], "next_cursor": after}

    return reads.run(found, view=TermsPage)


@router.get(
    "/terms/{terms_id}", response_model=TermsView, dependencies=[requires(Permission.TERMS_READ)]
)
def read_terms(terms_id: UUID, reads: SignedInReads) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: _whole(terms_queries(session, now).one(actor, terms_id, reads.names_of)),
        view=TermsView,
    )


@router.post("/terms", status_code=201, response_model=TermsView, dependencies=MANAGES)
@replays(KEPT)
def write_terms(sent: NewTerms, writes: SignedInWrites) -> Any:
    """Nobody sees it but our staff until somebody else publishes it."""
    text = TermsText(sent.text_en, sent.text_sw, sent.what_changed)
    command = WriteTerms(text, sent.approved_reference, sent.starts_at)
    return writes.run(
        lambda uow: _stored(uow, terms_commands(uow).write(command).id, writes.names_of),
        permit=lambda uow: terms_commands(uow).permit(),
        view=TermsView,
        status_code=201,
        reload=_again(writes),
    )


@router.post("/terms/{terms_id}/publish", response_model=TermsView, dependencies=MANAGES)
@replays(KEPT)
def publish_terms(terms_id: UUID, sent: TermsVersion, writes: SignedInWrites) -> Any:
    """By somebody else than who wrote it, signed in just now. Every seller is told, and it starts
    `terms.notice_days` later. The first text of all starts at once."""
    command = TermsDecision(terms_id, sent.version)
    return _step(terms_id, writes, lambda uow: terms_commands(uow).publish(command).id)


@router.post("/terms/{terms_id}/withdraw", response_model=TermsView, dependencies=MANAGES)
@replays(KEPT)
def withdraw_terms(terms_id: UUID, sent: TermsVersion, writes: SignedInWrites) -> Any:
    """Only before it starts (`terms_in_force`)."""
    command = TermsDecision(terms_id, sent.version)
    return _step(terms_id, writes, lambda uow: terms_commands(uow).withdraw(command).id)


def _step(terms_id: UUID, writes: Writes, change: Any) -> Any:
    actor, now, names_of = writes.context.actor, writes.context.now(), writes.names_of
    return writes.run(
        lambda uow: _stored(uow, change(uow), names_of),
        permit=lambda uow: terms_commands(uow).permit(),
        view=TermsView,
        latest=Latest(
            Subject("terms", terms_id),
            lambda session: _whole(terms_queries(session, now).one(actor, terms_id, names_of)),
        ),
        reload=_again(writes),
    )


def _again(writes: Writes) -> Any:
    return lambda uow, kept: _stored(uow, UUID(kept["id"]), writes.names_of)


def _stored(uow: UnitOfWork, terms_id: UUID, names_of: NamesOf) -> dict[str, Any]:
    queries = terms_queries(uow.session, uow.context.now())
    return _whole(queries.one(uow.context.actor, terms_id, names_of))


def _item(card: TermsCard) -> dict[str, Any]:
    row = card.row
    same = (
        "id version status number what_changed created_at wanted_start starts_at published_at"
        " withdrawn_at"
    )
    return {name: getattr(row, name) for name in same.split()} | {
        "written_by_name": card.name_of(row.written_by),
        "published_by_name": card.name_of(row.published_by),
    }


def _whole(card: TermsCard) -> dict[str, Any]:
    row = card.row
    return _item(card) | {
        "text_en": row.text_en,
        "text_sw": row.text_sw,
        "approved_reference": row.approved_reference,
    }


def _acceptance(card: AcceptanceCard) -> dict[str, Any]:
    row = card.row
    same = "terms_id organisation_id accepted_by language digest created_at"
    return {name: getattr(row, name) for name in same.split()} | {"number": card.number}
