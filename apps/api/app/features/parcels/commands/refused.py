from uuid import UUID

from app.features.parcels.commands.journal import ParcelJournal
from app.features.parcels.domain.errors import RefusedError
from app.features.parcels.ports import (
    ParcelRepository,
    PaymentStandings,
    PutBackParcel,
    RefusalAnswers,
    RefusalDoubts,
    RefusedParcel,
    ReturnLegs,
    ReturnNotPricedError,
    SealedParcel,
)
from app.shared.request_context import RequestContext
from app.shared.secret import Secret

ANY_ATTEMPTS = 1


class SendingRefusedBack:
    """A refused parcel goes home without anybody asking for it, once its recipient was told and had
    the time to object. When they could not be told, silence is no answer."""

    def __init__(
        self,
        context: RequestContext,
        parcels: ParcelRepository,
        payments: PaymentStandings,
        return_legs: ReturnLegs,
        answers: RefusalAnswers,
        doubts: RefusalDoubts,
        journal: ParcelJournal,
    ) -> None:
        self._context = context
        self._parcels = parcels
        self._payments = payments
        self._return_legs = return_legs
        self._answers = answers
        self._doubts = doubts
        self._journal = journal

    def send_back(self, parcel_id: UUID) -> bool:
        """False when it is not due after all, and while the seller still has to say whether the
        recipient's money came. Without a price for the way back, the watch over parcels that
        stand still finds it."""
        parcel = self._parcels.get_for_custody(parcel_id)
        if parcel is None or parcel.record.route.open_return_leg is not None:
            return False
        refusal = parcel.record.door_refusal
        if refusal is None or refusal.reason is None or refusal.in_doubt:
            return False
        answer = "AGREED"
        if not refusal.by_recipient:
            answer = self._answers.of(parcel_id, refusal.refused_at).answer
        if answer == "NOT_TOLD":
            parcel.doubt_refusal("NOT_TOLD", self._context.now())
            self._parcels.save(parcel)
            self._journal.record("parcel.refusal_answered", parcel)
            self._doubts.ask_a_person(parcel_id)
        if answer != "AGREED" or self._payments.waits_for_answer(parcel_id):
            return False
        try:
            leg = self._return_legs.plan(parcel.record)
            parcel.plan_return(leg, "REFUSED_BY_RECIPIENT", ANY_ATTEMPTS, self._context.now())
        except (ReturnNotPricedError, RefusedError):
            return False
        self._parcels.save(parcel)
        self._journal.record("parcel.refused_goes_back", parcel)
        return True


def refused_notice(parcels: ParcelRepository, parcel_id: UUID) -> RefusedParcel | None:
    """None once the recipient took it after all, or agreed to another place."""
    parcel = parcels.get_for_custody(parcel_id)
    refusal = parcel.record.door_refusal if parcel else None
    if parcel is None or refusal is None or refusal.reason is None or parcel.status == "DELIVERED":
        return None
    record = parcel.record
    return RefusedParcel(
        parcel_id,
        UUID(record.seller_organisation_id),
        record.tracking_number.value,
        Secret(record.recipient.phone.e164),
        refusal.reason,
        in_doubt=refusal.in_doubt,
    )


def sealed_notice(parcels: ParcelRepository, parcel_id: UUID) -> SealedParcel | None:
    parcel = parcels.get_for_custody(parcel_id)
    goods = parcel.record.contents.sealed_goods if parcel else None
    if parcel is None or goods is None or parcel.status == "CANCELLED":
        return None
    record = parcel.record
    return SealedParcel(
        parcel_id, record.tracking_number.value, Secret(record.recipient.phone.e164), goods
    )


def put_back_notice(parcels: ParcelRepository, parcel_id: UUID) -> PutBackParcel | None:
    parcel = parcels.get_for_custody(parcel_id)
    dispute = parcel.record.dispute if parcel else None
    if parcel is None or dispute is None or dispute.reason != "PUT_BACK":
        return None
    record = parcel.record
    return PutBackParcel(
        parcel_id, record.tracking_number.value, Secret(record.recipient.phone.e164)
    )
