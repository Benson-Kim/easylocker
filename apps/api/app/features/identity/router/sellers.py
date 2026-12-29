from datetime import date, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.features.identity.commands.review import DecideOnSeller, ReviewDocument
from app.features.identity.domain.document import DocumentKind, ReviewStatus
from app.features.identity.domain.organisation import Decision, LegalType, OrganisationStatus
from app.features.identity.router.organisations import OrganisationItem
from app.features.identity.router.shared import CurrentIdentity, Version, kept_id
from app.features.identity.wiring import Identity
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/sellers", tags=["sellers"])

REVIEWING = requires(Permission.ORGANISATIONS_REVIEW)
SUSPENDING = requires(Permission.ORGANISATIONS_SUSPEND)


class DecisionRequest(RequestModel):
    version: Version
    reason: Annotated[str, Field(min_length=3, max_length=500)] = Field(
        description="Kept for good and shown to the operations team. Leave out personal details."
    )


class DocumentReview(RequestModel):
    version: Version


class SellerItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    legal_type: LegalType
    country: str
    status: OrganisationStatus
    version: int
    created_at: datetime


class SellerPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[SellerItem]
    next_cursor: str | None


class DocumentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: DocumentKind
    mime: str
    size_bytes: int
    review_status: ReviewStatus
    reviewed_by: UUID | None
    expires_on: date | None
    version: int
    created_at: datetime


class DecisionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    decision: Decision
    reason: str
    decided_by: UUID
    organisation_version: int
    created_at: datetime


class DocumentView(DocumentItem, ReadView):
    pass


class SellerView(OrganisationItem, ReadView):
    documents: list[DocumentItem] = Field(description="Newest first, at most 50.")
    decisions: list[DecisionItem] = Field(description="Newest first, at most 50.")


@router.get("", response_model=SellerPage, dependencies=[REVIEWING])
def list_sellers(
    reads: SignedInReads,
    identity: CurrentIdentity,
    paging: Paging,
    status: OrganisationStatus = OrganisationStatus.PENDING,
) -> Any:
    """Sellers waiting for a decision, unless another status is asked for. Oldest first."""
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.queries(db, reads.context.now()).sellers(actor, status, paging),
        view=SellerPage,
    )


@router.get("/{organisation_id}", response_model=SellerView, dependencies=[REVIEWING])
def read_seller(organisation_id: UUID, reads: SignedInReads, identity: CurrentIdentity) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.queries(db, reads.context.now()).seller(actor, organisation_id),
        view=SellerView,
    )


def _shown(uow: UnitOfWork, identity: Identity, organisation_id: UUID) -> Any:
    return identity.queries(uow.session, uow.context.now()).seller(
        uow.context.actor, organisation_id
    )


def _decide(
    decision: Decision,
    organisation_id: UUID,
    sent: DecisionRequest,
    writes: Writes,
    identity: Identity,
) -> JSONResponse:
    actor = writes.context.actor
    command = DecideOnSeller(organisation_id, sent.version, decision, sent.reason)

    def work(uow: UnitOfWork) -> Any:
        identity.seller_reviews(uow).decide(command)
        return _shown(uow, identity, organisation_id)

    return writes.run(
        work,
        permit=lambda uow: identity.seller_reviews(uow).permit(organisation_id, decision),
        view=SellerView,
        latest=Latest(
            Subject("organisation", organisation_id),
            lambda db: identity.queries(db, writes.context.now()).seller(actor, organisation_id),
        ),
        reload=lambda uow, _: _shown(uow, identity, organisation_id),
    )


@router.post("/{organisation_id}/approve", response_model=SellerView, dependencies=[REVIEWING])
@replays(Replay.rebuilt(kept_id))
def approve_seller(
    organisation_id: UUID, sent: DecisionRequest, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """A pending seller may book from now on."""
    return _decide(Decision.APPROVED, organisation_id, sent, writes, identity)


@router.post("/{organisation_id}/reject", response_model=SellerView, dependencies=[REVIEWING])
@replays(Replay.rebuilt(kept_id))
def reject_seller(
    organisation_id: UUID, sent: DecisionRequest, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Closes a pending seller for good. The business can register again."""
    return _decide(Decision.REJECTED, organisation_id, sent, writes, identity)


@router.post("/{organisation_id}/suspend", response_model=SellerView, dependencies=[SUSPENDING])
@replays(Replay.rebuilt(kept_id))
def suspend_seller(
    organisation_id: UUID, sent: DecisionRequest, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Stops new bookings. Parcels already booked go on, and the seller still sees them."""
    return _decide(Decision.SUSPENDED, organisation_id, sent, writes, identity)


@router.post("/{organisation_id}/reinstate", response_model=SellerView, dependencies=[SUSPENDING])
@replays(Replay.rebuilt(kept_id))
def reinstate_seller(
    organisation_id: UUID, sent: DecisionRequest, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    return _decide(Decision.REINSTATED, organisation_id, sent, writes, identity)


def _review(command: ReviewDocument, writes: Writes, identity: Identity) -> JSONResponse:
    actor, seller_id, document_id = (
        writes.context.actor,
        command.organisation_id,
        command.document_id,
    )

    def work(uow: UnitOfWork) -> Any:
        identity.seller_reviews(uow).review_document(command)
        return identity.queries(uow.session, uow.context.now()).document(
            actor, seller_id, document_id
        )

    return writes.run(
        work,
        permit=lambda uow: identity.seller_reviews(uow).permit_document_review(seller_id),
        view=DocumentView,
        latest=Latest(
            Subject("document", document_id),
            lambda db: identity.queries(db, writes.context.now()).document(
                actor, seller_id, document_id
            ),
        ),
    )


@router.post(
    "/{organisation_id}/documents/{document_id}/accept",
    response_model=DocumentView,
    dependencies=[REVIEWING],
)
def accept_document(
    organisation_id: UUID,
    document_id: UUID,
    sent: DocumentReview,
    writes: SignedInWrites,
    identity: CurrentIdentity,
) -> Any:
    command = ReviewDocument(organisation_id, document_id, sent.version, accepted=True)
    return _review(command, writes, identity)


@router.post(
    "/{organisation_id}/documents/{document_id}/reject",
    response_model=DocumentView,
    dependencies=[REVIEWING],
)
def reject_document(
    organisation_id: UUID,
    document_id: UUID,
    sent: DocumentReview,
    writes: SignedInWrites,
    identity: CurrentIdentity,
) -> Any:
    command = ReviewDocument(organisation_id, document_id, sent.version, accepted=False)
    return _review(command, writes, identity)
