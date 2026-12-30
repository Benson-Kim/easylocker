from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

from app.features.claims.domain.claim import Answer, Claim, Paid
from app.features.claims.domain.kinds import (
    UNDECIDED,
    ClaimKind,
    ClaimStatus,
    ClaimStep,
    Part,
    Side,
)
from app.features.claims.events import CLAIM_PAYABLE
from app.features.claims.policy import ClaimPolicy
from app.features.claims.ports import ClaimedParcel, ClaimRules, Claims, Parcels, Tellers
from app.shared.errors import Conflict, NotFound, Unauthenticated, ValidationFailed
from app.shared.fresh import require_fresh_sign_in
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.uninvolved import Uninvolved

DECIDED_FOR = (ClaimStatus.APPROVED, ClaimStatus.PAID)


@dataclass(frozen=True)
class TellClaim:
    parcel_id: UUID
    kind: ClaimKind
    side: Side
    note: str = field(repr=False)


@dataclass(frozen=True)
class TellIncident:
    """One robbery, one fire: each parcel has a claim of its own, and all of them one incident."""

    parcel_ids: tuple[UUID, ...]
    kind: ClaimKind
    note: str = field(repr=False)


@dataclass(frozen=True)
class ClaimStepTaken:
    claim_id: UUID
    version: int
    note: str = field(repr=False)


@dataclass(frozen=True)
class PrepareAnswer:
    claim_id: UUID
    version: int
    answer: Answer


@dataclass(frozen=True)
class PaidByHand:
    claim_id: UUID
    version: int
    part: Part
    reference: str
    paid_at: datetime


class ClaimCommands:
    def __init__(
        self,
        context: RequestContext,
        claims: Claims,
        parcels: Parcels,
        rules: ClaimRules,
        tellers: Tellers,
        audit: AuditTrail,
        outbox: Outbox,
        policy: ClaimPolicy,
        uninvolved: Uninvolved,
    ) -> None:
        self._context = context
        self._claims = claims
        self._parcels = parcels
        self._rules = rules
        self._tellers = tellers
        self._audit = audit
        self._outbox = outbox
        self._policy = policy
        self._uninvolved = uninvolved

    def permit_filing(self) -> None:
        self._policy.file(self._context.actor)

    def permit_preparing(self) -> None:
        self._policy.prepare(self._context.actor)

    def permit_deciding(self) -> None:
        self._policy.decide(self._context.actor, is_owners_matter=True)

    def permit_paying(self) -> None:
        self._policy.pay(self._context.actor)

    def tell_own(self, command: TellClaim) -> Claim:
        """The seller about its own parcel."""
        seller_id, now = self._policy.file(self._context.actor), self._context.now()
        parcel = self._parcel_to_claim(command.parcel_id, seller_id)
        late = self._rules.sellers_may_tell_for(now)
        if parcel.ended_at is not None and now - parcel.ended_at > late:
            raise Conflict(
                "That was long ago, so we have to talk about it. Call us.", code="call_about_it"
            )
        return self._tell(parcel, command.kind, Side.SELLER, command.note)

    def tell_for_somebody(self, command: TellClaim) -> Claim:
        """Our staff write down what a seller or a buyer told them. Never refused for being late."""
        self.permit_preparing()
        self._require_uninvolved(command.parcel_id)
        parcel = self._parcel_to_claim(command.parcel_id)
        return self._tell(parcel, command.kind, command.side, command.note)

    def tell_incident(self, command: TellIncident) -> UUID:
        self.permit_preparing()
        incident_id = uuid4()
        parcel_ids = sorted(set(command.parcel_ids), key=str)
        self._require_uninvolved(*parcel_ids)
        for parcel_id in parcel_ids:
            parcel = self._parcel_to_claim(parcel_id)
            if not parcel.is_with_us:
                raise Conflict(
                    "One of these parcels is not with us.",
                    code="parcel_not_with_us",
                    details={"parcel_id": str(parcel_id)},
                )
            self._tell(parcel, command.kind, Side.SYSTEM, command.note, incident_id)
        return incident_id

    def tell_missing(self, parcel_id: UUID) -> bool:
        """Nothing was heard of it for too long, so nobody has to ask first."""
        parcel, now = self._parcel_to_claim(parcel_id), self._context.now()
        if now - parcel.last_record_at < self._rules.missing_after(now):
            return False
        if self._claims.lock_for(parcel_id) is not None:
            return False
        self._tell(parcel, ClaimKind.LOST, Side.SYSTEM, None)
        return True

    def close_if_found(self, claim_id: UUID) -> bool:
        claim = self._claims.lock(claim_id)
        if claim is None or claim.told_by is not Side.SYSTEM or claim.status not in UNDECIDED:
            return False
        parcel = self._parcel(claim.parcel_id)
        if parcel.last_record_at <= claim.told_at:
            return False
        before = claim.version
        claim.found(self._context.now())
        self._saved(claim, before, ClaimStep.CLOSED, None)
        return True

    def seen_again(self, parcel_id: UUID, at: datetime) -> bool:
        """A parcel that was given up as lost turned up somewhere. Nothing of it is paid before a
        person knows, and what was paid already needs a look."""
        claim = self._claims.lock_for(parcel_id)
        if claim is None or claim.status not in DECIDED_FOR or claim.look_because is not None:
            return False
        if at <= claim.updated_at or self._parcel(parcel_id).status != "LOST":
            return False
        before = claim.version
        claim.found(self._context.now())
        self._saved(claim, before, ClaimStep.TOLD, None, Side.SYSTEM)
        self._tellers.tell_who_decides()
        return True

    def papers_complete(self, command: ClaimStepTaken) -> Claim:
        self.permit_preparing()
        claim = self._at_version(command.claim_id, command.version)
        now = self._context.now()
        claim.papers_complete(self._rules.clocks(now), now)
        return self._saved(claim, command.version, ClaimStep.PAPERS, command.note)

    def prepare(self, command: PrepareAnswer) -> Claim:
        self.permit_preparing()
        claim = self._at_version(command.claim_id, command.version)
        claim.prepare(command.answer, self._person(), self._context.now())
        self._saved(claim, command.version, ClaimStep.PREPARED, command.answer.reason)
        if claim.is_owners_matter:
            self._tellers.tell_administrators()
        self._tellers.tell_who_decides()
        return claim

    def send_back(self, command: ClaimStepTaken) -> Claim:
        claim = self._to_decide(command)
        claim.send_back(self._person(), self._context.now())
        return self._saved(claim, command.version, ClaimStep.SENT_BACK, command.note)

    def decide(self, command: ClaimStepTaken) -> Claim:
        """Agrees to exactly what was prepared. A parcel that is still on its way ends with it."""
        claim, now = self._to_decide(command), self._context.now()
        require_fresh_sign_in(self._context, self._rules.fresh_for(now))
        claim.decide(self._person(), self._rules.clocks(now), now)
        if claim.status is ClaimStatus.HALF_DECIDED:
            return self._saved(claim, command.version, ClaimStep.AGREED, command.note)
        if claim.status is ClaimStatus.REFUSED:
            self._saved(claim, command.version, ClaimStep.REFUSED, command.note)
        else:
            is_lost = claim.kind is ClaimKind.LOST
            self._parcels.give_up(claim.parcel_id, claim.id, is_lost=is_lost)
            self._saved(claim, command.version, ClaimStep.APPROVED, command.note)
            self._outbox.enqueue(CLAIM_PAYABLE, {}, subject=Subject("claim", claim.id))
        self._tellers.tell_seller(claim.seller_id)
        return claim

    def object_own(self, claim_id: UUID, note: str) -> Claim:
        seller_id = self._policy.file(self._context.actor)
        claim = self._claims.lock(claim_id)
        if claim is None or claim.seller_id != seller_id:
            raise _not_found()
        return self._object(claim, Side.SELLER, note)

    def object_for_somebody(self, command: ClaimStepTaken, side: Side) -> Claim:
        self.permit_preparing()
        claim = self._at_version(command.claim_id, command.version)
        return self._object(claim, side, command.note)

    def close(self, command: ClaimStepTaken) -> Claim:
        """Whoever told us takes it back, or it was found."""
        self.permit_preparing()
        claim = self._at_version(command.claim_id, command.version)
        claim.close(self._context.now())
        return self._saved(claim, command.version, ClaimStep.CLOSED, command.note)

    def looked(self, command: ClaimStepTaken) -> Claim:
        self.permit_deciding()
        claim = self._at_version(command.claim_id, command.version)
        claim.looked(self._person(), self._context.now())
        return self._saved(claim, command.version, ClaimStep.LOOKED, command.note)

    def pay_by_hand(self, command: PaidByHand) -> Claim:
        """Finance paid it elsewhere and writes the provider's reference down. Only what may be
        paid now, and never by who prepared or decided it."""
        self.permit_paying()
        now, person = self._context.now(), self._person()
        require_fresh_sign_in(self._context, self._rules.fresh_for(now))
        claim = self._at_version(command.claim_id, command.version)
        claim.require_other_payer(person)
        if command.paid_at > now:
            raise ValidationFailed("That is in the future.", code="time_in_the_future")
        already = {(one.part, one.reference) for one in claim.paid}
        if (command.part, command.reference) not in already:
            if command.part not in claim.left():
                raise Conflict("Nothing of this is to be paid.", code="nothing_to_pay")
            if self._parcels.is_in_doubt(claim.parcel_id):
                raise Conflict(
                    "The parcel is on hold or was seen again, or somebody objects to what was"
                    " written down about it. End that first.",
                    code="claim_in_doubt",
                )
        paid = Paid(command.part, command.reference, command.paid_at, person)
        self._paid(claim, paid, in_doubt=False)
        return claim

    def paid(self, claim_id: UUID, part: Part, reference: str, paid_at: datetime) -> None:
        """Only once the provider itself confirmed that the money left. Then it is always written
        down. When it should not have left, somebody has to look at it."""
        claim = self._claims.lock(claim_id)
        if claim is None:
            raise _not_found()
        in_doubt = self._parcels.is_in_doubt(claim.parcel_id)
        self._paid(claim, Paid(part, reference, paid_at, None), in_doubt=in_doubt)

    def _paid(self, claim: Claim, paid: Paid, *, in_doubt: bool) -> None:
        before = claim.version
        if not claim.was_paid(paid, in_doubt=in_doubt, now=self._context.now()):
            return
        self._claims.add_payment(claim, paid)
        self._saved(claim, before, ClaimStep.PAID, f"{paid.part.value}: {paid.reference}")
        self._tellers.tell_seller(claim.seller_id)
        if claim.look_because is not None:
            self._tellers.tell_who_decides()

    def _tell(
        self,
        parcel: ClaimedParcel,
        kind: ClaimKind,
        side: Side,
        note: str | None,
        incident_id: UUID | None = None,
    ) -> Claim:
        now = self._context.now()
        clocks = self._rules.clocks(now)
        if not parcel.was_with_us:
            raise Conflict("We never had this parcel.", code="parcel_never_with_us")
        claim = self._claims.lock_for(parcel.id)
        if claim is None:
            fresh = Claim.tell(
                parcel.id, parcel.seller_id, kind, side, parcel.booked, clocks, now, incident_id
            )
            if self._claims.add(fresh):
                self._noted(fresh, ClaimStep.TOLD, note, side)
                return fresh
            claim = self._claims.lock_for(parcel.id)
            if claim is None:
                raise AssertionError("somebody else opened it, so it is there")
        before = claim.version
        claim.tell_again(kind, side, clocks, now)
        if incident_id is not None:
            claim.incident_id = incident_id
        return self._saved(claim, before, ClaimStep.TOLD, note, side)

    def _object(self, claim: Claim, side: Side, note: str) -> Claim:
        before, now = claim.version, self._context.now()
        claim.object(self._rules.clocks(now), now)
        self._saved(claim, before, ClaimStep.OBJECTED, note, side)
        self._tellers.tell_who_decides()
        return claim

    def _to_decide(self, command: ClaimStepTaken) -> Claim:
        claim = self._at_version(command.claim_id, command.version)
        self._policy.decide(self._context.actor, is_owners_matter=claim.is_owners_matter)
        return claim

    def _at_version(self, claim_id: UUID, version: int) -> Claim:
        claim = self._claims.lock(claim_id)
        if claim is None:
            raise _not_found()
        self._require_uninvolved(claim.parcel_id)
        claim.require_version(version)
        return claim

    def _parcel_to_claim(self, parcel_id: UUID, seller_id: UUID | None = None) -> ClaimedParcel:
        """The claim is locked before its parcel, as whoever decides does."""
        self._claims.lock_for(parcel_id)
        return self._parcel(parcel_id, seller_id)

    def _parcel(self, parcel_id: UUID, seller_id: UUID | None = None) -> ClaimedParcel:
        parcel = self._parcels.find(parcel_id, seller_id)
        if parcel is None:
            raise NotFound("Parcel not found.")
        return parcel

    def _require_uninvolved(self, *parcel_ids: UUID) -> None:
        for parcel_id in parcel_ids:
            self._uninvolved.require(Subject("parcel", parcel_id), self._context.actor.id)

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Unauthenticated
        return self._context.actor.id

    def _saved(
        self,
        claim: Claim,
        before: int,
        step: ClaimStep,
        note: str | None,
        side: Side | None = None,
    ) -> Claim:
        self._claims.save(claim, before)
        self._noted(claim, step, note, side)
        return claim

    def _noted(self, claim: Claim, step: ClaimStep, note: str | None, side: Side | None) -> None:
        self._claims.note(claim, step, self._context.actor.id, note, side)
        about = Subject("claim", claim.id)
        self._audit.record(
            AuditRecord(f"claim.{step.value}", about, claim.snapshot(), version=claim.version)
        )


class ChasingClaims:
    """Tells people of a claim that waits for them too long. It decides nothing."""

    def __init__(self, context: RequestContext, claims: Claims, tellers: Tellers) -> None:
        self._context = context
        self._claims = claims
        self._tellers = tellers

    def run(self, limit: int) -> int:
        overdue: Collection[UUID] = self._claims.overdue(self._context.now(), limit)
        if overdue:
            self._tellers.tell_who_decides()
        return len(overdue)


def _not_found() -> NotFound:
    return NotFound("Claim not found.")
