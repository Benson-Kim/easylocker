from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import AwareDatetime, BaseModel, Field

from app.features.claims.commands import (
    ClaimStepTaken,
    PaidByHand,
    PrepareAnswer,
    TellClaim,
    TellIncident,
)
from app.features.claims.domain.claim import Answer, Claim
from app.features.claims.domain.kinds import (
    ClaimKind,
    ClaimStatus,
    ClaimStep,
    LookBecause,
    NoLimit,
    NotPaid,
    Part,
    Side,
    TermsOf,
)
from app.features.claims.queries import ClaimCard, ClaimFilter, WholeClaim
from app.features.claims.wiring import ClaimPartners, claim_commands, claim_queries, show_claim
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["claims"])

FILES = [requires(Permission.CLAIMS_FILE)]
READS = [requires(Permission.CLAIMS_READ)]
PREPARES = [requires(Permission.CLAIMS_PREPARE)]
DECIDES = [requires(Permission.CLAIMS_DECIDE_GRAVE)]
PAYS = [requires(Permission.CLAIMS_PAY)]
KEPT = Replay.rebuilt(lambda result: {"id": str(result["id"])})
"""What people typed is not kept with the answer."""


def get_partners(request: Request) -> ClaimPartners:
    partners: ClaimPartners = request.app.state.claim_partners
    return partners


Partners = Annotated[ClaimPartners, Depends(get_partners)]
Note = Annotated[str, Field(min_length=3, max_length=2000)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Amount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class OwnClaim(RequestModel):
    parcel_id: UUID
    kind: ClaimKind
    note: Note = Field(description="What happened. No codes and no phone numbers.")


class ToldClaim(OwnClaim):
    side: Literal[Side.SELLER, Side.BUYER]


class Incident(RequestModel):
    parcel_ids: Annotated[list[UUID], Field(min_length=1, max_length=50)]
    kind: ClaimKind
    note: Note


class Step(RequestModel):
    version: Version
    note: Note


class Objection(RequestModel):
    note: Note


class ToldObjection(Step):
    side: Literal[Side.SELLER, Side.BUYER]


class Proposal(RequestModel):
    """What it was worth by the papers, or why it is not paid. The amounts follow from that and
    from what was agreed at booking."""

    version: Version
    proven: Amount
    not_paid: NotPaid | None = None
    no_limit: NoLimit | None = None
    terms_of: TermsOf = Field(description="Whose terms decide: the carrier's come first.")
    carrier_terms: Annotated[str, Field(min_length=1, max_length=300)] | None = None
    reason: Note = Field(description="The seller reads this.")
    evidence: Annotated[str, Field(min_length=1, max_length=1000)] | None = Field(
        default=None,
        description="Where it is kept. Needed for `no_limit`, `refused_goods` and"
        " `false_contents`. The seller does not read this.",
    )


class HandPayment(RequestModel):
    version: Version
    part: Part
    reference: Annotated[str, Field(min_length=4, max_length=64, pattern=r"^[A-Za-z0-9-]+$")]
    paid_at: AwareDatetime


class PaidPart(BaseModel):
    part: Part
    reference: str
    paid_at: datetime
    by_name: str | None


class OwnClaimItem(BaseModel):
    """`buyer_told` is not said here: a seller hears what we answer, and not who else asked."""

    id: UUID
    version: int
    parcel_id: UUID
    tracking_number: str | None
    kind: ClaimKind
    status: ClaimStatus
    told_at: datetime
    decide_by: datetime | None
    wall_at: datetime = Field(description="The last day to pay it, if it is paid.")
    declared_value: Decimal | None
    limit_at_booking: Decimal | None
    currency: str
    goods: Decimal | None = Field(description="Set once it is decided.")
    price: Decimal | None
    not_paid: NotPaid | None
    reason: str | None
    decided_at: datetime | None
    pay_by: datetime | None
    can_object: bool
    paid: list[PaidPart]


class OwnClaimView(OwnClaimItem, ReadView):
    pass


class OwnClaimPage(ReadView):
    items: list[OwnClaimItem]
    next_cursor: str | None


class ClaimItem(BaseModel):
    id: UUID
    version: int
    parcel_id: UUID
    tracking_number: str | None
    organisation_id: UUID
    kind: ClaimKind
    status: ClaimStatus
    told_by: Side
    told_at: datetime
    created_at: datetime
    incident_id: UUID | None
    due_at: datetime | None
    decide_by: datetime | None
    pay_by: datetime | None
    alarm_at: datetime
    wall_at: datetime
    look_because: LookBecause | None


class NoteView(BaseModel):
    step: ClaimStep
    side: Side | None
    at: datetime
    by: UUID | None
    by_name: str | None
    text: str | None


class AnswersFor(BaseModel):
    """Who had it when it went wrong, by the record. Empty and `is_disputed` while somebody
    objects: then nobody is charged."""

    kind: str | None
    id: UUID | None
    is_disputed: bool


class ClaimView(ClaimItem, ReadView):
    declared_value: Decimal | None
    limit_at_booking: Decimal | None
    price_paid: Decimal
    currency: str
    terms_id: UUID | None
    is_sealed: bool = Field(description="Nobody looked inside before it left.")
    papers_at: datetime | None
    proven_value: Decimal | None
    not_paid: NotPaid | None
    no_limit: NoLimit | None
    terms_of: TermsOf | None
    carrier_terms: str | None
    reason: str | None
    evidence: str | None
    goods: Decimal | None
    price: Decimal | None
    prepared_by_name: str | None
    decided_by_name: str | None
    second_by_name: str | None
    decided_at: datetime | None
    is_owners_matter: bool
    paid: list[PaidPart]
    buyer_told: bool = Field(
        description="Tell them that the seller is paid and not they, and that we do not hold"
        " their money: they ask the seller for it."
    )
    answers: AnswersFor
    is_in_doubt: bool = Field(description="On hold or objected to. Nothing is paid until then.")
    last_record_at: datetime | None
    counts_as_lost: bool
    earlier_of_seller: int = Field(description="Claims in 180 days. A sign, not a reason.")
    earlier_of_recipient: int
    notes: list[NoteView]


class ClaimPage(ReadView):
    items: list[ClaimItem]
    next_cursor: str | None


class IncidentView(ReadView):
    incident_id: UUID
    claims: int


def claim_filter(
    status: ClaimStatus | None = None,
    parcel_id: UUID | None = None,
    incident_id: UUID | None = None,
    overdue: bool = False,
    wants_a_look: bool = False,
) -> ClaimFilter:
    return ClaimFilter(status, parcel_id, incident_id, overdue, wants_a_look)


@router.post("/own-claims", status_code=201, response_model=OwnClaimView, dependencies=FILES)
@replays(KEPT)
def tell_own_claim(sent: OwnClaim, writes: SignedInWrites, partners: Partners) -> Any:
    """For the seller. Telling twice about one parcel makes no second claim. `call_about_it` when
    the parcel ended long ago."""
    command = TellClaim(sent.parcel_id, sent.kind, Side.SELLER, sent.note)
    return _own(writes, partners, lambda uow: _commands(uow, partners).tell_own(command), 201)


@router.get("/own-claims", response_model=OwnClaimPage, dependencies=FILES)
def list_own_claims(
    reads: SignedInReads,
    paging: Paging,
    partners: Partners,
    parcel_id: UUID | None = None,
) -> Any:
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> Any:
        queries = claim_queries(session, partners, reads.names_of, now)
        cards, after = queries.page(actor, ClaimFilter(parcel_id=parcel_id), paging)
        return {"items": [_own_item(card) for card in cards], "next_cursor": after}

    return reads.run(found, view=OwnClaimPage)


@router.post("/own-claims/{claim_id}/objection", response_model=OwnClaimView, dependencies=FILES)
@replays(KEPT)
def object_to_answer(
    claim_id: UUID, sent: Objection, writes: SignedInWrites, partners: Partners
) -> Any:
    """Against a refusal, or an amount that was not paid yet. Other people decide then."""
    return _own(
        writes, partners, lambda uow: _commands(uow, partners).object_own(claim_id, sent.note), 200
    )


@router.get("/claims", response_model=ClaimPage, dependencies=READS)
def list_claims(
    reads: SignedInReads,
    paging: Paging,
    partners: Partners,
    wanted: Annotated[ClaimFilter, Depends(claim_filter)],
) -> Any:
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> Any:
        queries = claim_queries(session, partners, reads.names_of, now)
        cards, after = queries.page(actor, wanted, paging)
        return {"items": [_item(card) for card in cards], "next_cursor": after}

    return reads.run(found, view=ClaimPage)


@router.get("/claims/{claim_id}", response_model=ClaimView, dependencies=READS)
def read_claim(claim_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    return reads.run_recorded(
        lambda uow: _whole(show_claim(uow, partners, reads.names_of, claim_id)), view=ClaimView
    )


@router.post("/claims", status_code=201, response_model=ClaimView, dependencies=PREPARES)
@replays(KEPT)
def tell_claim(sent: ToldClaim, writes: SignedInWrites, partners: Partners) -> Any:
    """What a seller or a buyer told us. One parcel has one claim, whoever tells of it."""
    command = TellClaim(sent.parcel_id, sent.kind, Side(sent.side), sent.note)
    return _change(
        writes, partners, lambda uow: _commands(uow, partners).tell_for_somebody(command), 201
    )


@router.post(
    "/claims/incident", status_code=201, response_model=IncidentView, dependencies=PREPARES
)
def tell_incident(sent: Incident, writes: SignedInWrites, partners: Partners) -> Any:
    """One robbery or accident with several parcels. Each has a claim of its own, found again at
    `GET /claims?incident_id=`."""
    command = TellIncident(tuple(sent.parcel_ids), sent.kind, sent.note)

    def work(uow: UnitOfWork) -> Any:
        incident_id = _commands(uow, partners).tell_incident(command)
        return {"incident_id": incident_id, "claims": len(set(sent.parcel_ids))}

    return writes.run(
        work,
        permit=lambda uow: _commands(uow, partners).permit_preparing(),
        view=IncidentView,
        status_code=201,
    )


@router.post("/claims/{claim_id}/papers", response_model=ClaimView, dependencies=PREPARES)
@replays(KEPT)
def papers_are_complete(
    claim_id: UUID, sent: Step, writes: SignedInWrites, partners: Partners
) -> Any:
    """The days to decide start now."""
    return _step(claim_id, sent, writes, partners, "papers_complete")


@router.post("/claims/{claim_id}/prepare", response_model=ClaimView, dependencies=PREPARES)
@replays(KEPT)
def prepare_answer(
    claim_id: UUID, sent: Proposal, writes: SignedInWrites, partners: Partners
) -> Any:
    """`evidence_needed` where people will fight about it. After an objection only by somebody who
    had no part before (`third_person_needed`)."""
    given = sent.model_dump(exclude={"version"})
    command = PrepareAnswer(claim_id, sent.version, Answer(**given))
    return _change(
        writes, partners, lambda uow: _commands(uow, partners).prepare(command), 200, claim_id
    )


@router.post("/claims/{claim_id}/send-back", response_model=ClaimView, dependencies=DECIDES)
@replays(KEPT)
def send_answer_back(claim_id: UUID, sent: Step, writes: SignedInWrites, partners: Partners) -> Any:
    return _step(claim_id, sent, writes, partners, "send_back")


@router.post("/claims/{claim_id}/decide", response_model=ClaimView, dependencies=DECIDES)
@replays(KEPT)
def decide_claim(claim_id: UUID, sent: Step, writes: SignedInWrites, partners: Partners) -> Any:
    """Agrees to exactly what was prepared, signed in just now. Finance, or for `is_owners_matter`
    two of finance or operations. `parcel_on_hold` while the parcel may not move."""
    return _step(claim_id, sent, writes, partners, "decide")


@router.post("/claims/{claim_id}/objection", response_model=ClaimView, dependencies=PREPARES)
@replays(KEPT)
def write_objection_down(
    claim_id: UUID, sent: ToldObjection, writes: SignedInWrites, partners: Partners
) -> Any:
    """What a seller or a buyer told us about our answer."""
    command, side = ClaimStepTaken(claim_id, sent.version, sent.note), Side(sent.side)
    return _change(
        writes,
        partners,
        lambda uow: _commands(uow, partners).object_for_somebody(command, side),
        200,
        claim_id,
    )


@router.post("/claims/{claim_id}/close", response_model=ClaimView, dependencies=PREPARES)
@replays(KEPT)
def close_claim(claim_id: UUID, sent: Step, writes: SignedInWrites, partners: Partners) -> Any:
    """It was found, or whoever told us takes it back. Telling again opens it again."""
    return _step(claim_id, sent, writes, partners, "close")


@router.post("/claims/{claim_id}/looked", response_model=ClaimView, dependencies=DECIDES)
@replays(KEPT)
def looked_at_claim(claim_id: UUID, sent: Step, writes: SignedInWrites, partners: Partners) -> Any:
    """Ends `look_because`, by somebody who neither decided nor paid it."""
    return _step(claim_id, sent, writes, partners, "looked")


@router.post("/claims/{claim_id}/paid", response_model=ClaimView, dependencies=PAYS)
@replays(KEPT)
def write_payment_down(
    claim_id: UUID, sent: HandPayment, writes: SignedInWrites, partners: Partners
) -> Any:
    """Paid by hand elsewhere, with the provider's reference. Never by who prepared or decided it
    (`other_person_pays`). `reference_used` when it paid something else, `claim_in_doubt` while the
    parcel is on hold or somebody objects."""
    command = PaidByHand(claim_id, sent.version, sent.part, sent.reference, sent.paid_at)
    return _change(
        writes, partners, lambda uow: _commands(uow, partners).pay_by_hand(command), 200, claim_id
    )


def _commands(uow: UnitOfWork, partners: ClaimPartners) -> Any:
    return claim_commands(uow, partners)


def _step(claim_id: UUID, sent: Step, writes: Writes, partners: ClaimPartners, name: str) -> Any:
    command = ClaimStepTaken(claim_id, sent.version, sent.note)
    return _change(
        writes,
        partners,
        lambda uow: getattr(_commands(uow, partners), name)(command),
        200,
        claim_id,
    )


def _change(
    writes: Writes,
    partners: ClaimPartners,
    change: Any,
    status_code: int,
    claim_id: UUID | None = None,
) -> Any:
    """The command itself asks the policy, before it reads or changes anything."""
    actor, now, names_of = writes.context.actor, writes.context.now(), writes.names_of

    def load(session: Any, found_id: UUID) -> Any:
        return _whole(claim_queries(session, partners, names_of, now).whole(actor, found_id))

    def work(uow: UnitOfWork) -> Any:
        claim: Claim = change(uow)
        return load(uow.session, claim.id)

    def permit(uow: UnitOfWork) -> None:
        claim_queries(uow.session, partners, names_of, now).permit(actor)

    return writes.run(
        work,
        permit=permit,
        view=ClaimView,
        status_code=status_code,
        latest=Latest(Subject("claim", claim_id), lambda session: load(session, claim_id))
        if claim_id
        else None,
        reload=lambda uow, kept: load(uow.session, UUID(kept["id"])),
    )


def _own(writes: Writes, partners: ClaimPartners, change: Any, status_code: int) -> Any:
    actor, now, names_of = writes.context.actor, writes.context.now(), writes.names_of

    def load(uow: UnitOfWork, found_id: UUID) -> Any:
        return _own_item(claim_queries(uow.session, partners, names_of, now).one(actor, found_id))

    return writes.run(
        lambda uow: load(uow, change(uow).id),
        permit=lambda uow: _commands(uow, partners).permit_filing(),
        view=OwnClaimView,
        status_code=status_code,
        reload=lambda uow, kept: load(uow, UUID(kept["id"])),
    )


def _pick(row: Any, names: str) -> dict[str, Any]:
    return {name: getattr(row, name) for name in names.split()}


def _paid(card: ClaimCard) -> list[dict[str, Any]]:
    return [
        _pick(one, "part reference paid_at") | {"by_name": card.name_of(one.paid_by)}
        for one in card.paid
    ]


def _own_item(card: ClaimCard) -> dict[str, Any]:
    row = card.row
    is_decided = row.decided_at is not None
    paid = [one | {"by_name": None} for one in _paid(card)]
    said = _pick(row, "goods price not_paid reason decided_at pay_by")
    return (
        _pick(
            row,
            "id version parcel_id kind status told_at decide_by wall_at declared_value"
            " limit_at_booking currency",
        )
        | {name: value if is_decided else None for name, value in said.items()}
        | {
            "tracking_number": card.tracking_number,
            "can_object": row.status == ClaimStatus.REFUSED.value
            or (row.status == ClaimStatus.APPROVED.value and not paid),
            "paid": paid,
        }
    )


def _item(card: ClaimCard) -> dict[str, Any]:
    same = (
        "id version parcel_id organisation_id kind status told_by told_at created_at incident_id"
        " due_at decide_by pay_by alarm_at wall_at look_because"
    )
    return _pick(card.row, same) | {"tracking_number": card.tracking_number}


def _whole(claim: WholeClaim) -> dict[str, Any]:
    card, row, more = claim.card, claim.card.row, claim.more
    same = (
        "declared_value limit_at_booking price_paid currency terms_id is_sealed papers_at"
        " proven_value not_paid no_limit terms_of carrier_terms reason evidence goods price"
        " decided_at"
    )
    return (
        _item(card)
        | _pick(row, same)
        | _pick(
            more,
            "is_in_doubt last_record_at counts_as_lost earlier_of_seller earlier_of_recipient",
        )
        | {
            "prepared_by_name": card.name_of(row.prepared_by),
            "decided_by_name": card.name_of(row.decided_by),
            "second_by_name": card.name_of(row.second_by),
            "is_owners_matter": row.no_limit is not None,
            "paid": _paid(card),
            "buyer_told": any(note.side == Side.BUYER.value for note in claim.notes),
            "answers": _pick(more.answers, "kind id is_disputed"),
            "notes": [
                _pick(note, "step side by text")
                | {
                    "at": note.created_at,
                    "by_name": claim.writers.get(note.by) if note.by else None,
                }
                for note in claim.notes
            ],
        }
    )
