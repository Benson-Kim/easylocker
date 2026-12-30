"""What the pages for people without an account show, put together from what other features know."""

from collections.abc import Callable, Collection, Sequence
from datetime import datetime
from typing import Literal, cast, get_args
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.queries import locked_since, recipient_code
from app.features.access_grants.wiring import AccessGrantTools, asking_again
from app.features.buyers.domain.code_state import Code, LastMessage
from app.features.buyers.domain.collector import Collector
from app.features.buyers.domain.payment import Claim, MoneyBack, PayTo
from app.features.buyers.domain.payment import Payment as SellerPayment
from app.features.buyers.domain.phone_check import Wish
from app.features.buyers.domain.story import Happening, Spot
from app.features.buyers.domain.waiting import DAYS_SHOWN, NEWS_IS_OLD_AFTER, Place, PlaceDay
from app.features.buyers.ports import (
    Door,
    MoreTime,
    NoMoreTime,
    Payment,
    Preferences,
    RefusalReason,
    SeenParcel,
    SentMessage,
)
from app.features.buyers.queries import named_collectors
from app.features.buyers.wiring import live_phone_check
from app.features.custody.queries import is_arrival_in_doubt
from app.features.devices.queries import place_last_heard_of
from app.features.identity.queries import holders_of, organisation_names
from app.features.locations.queries import (
    DirectoryEntry,
    directory,
    opening_days,
    out_since,
    was_open_for,
)
from app.features.messages.domain.kinds import CAN_BE_STOPPED, Language
from app.features.messages.domain.kinds import Wish as MessageWish
from app.features.messages.ports import PhoneCheck
from app.features.messages.queries import (
    chosen_for,
    last_code_message,
    nothing_gets_out_since,
    refusal_notice,
    sent_to_recipient,
)
from app.features.messages.wiring import (
    About,
    Draft,
    ExpectedDay,
    Kind,
    MessagePartners,
    choose_for_recipient,
    expected_day,
    tell,
    tell_phone_check,
    usual_language,
)
from app.features.parcels.commands.more_time import AskForMoreTime
from app.features.parcels.queries import (
    AddressCard,
    ParcelNews,
    ParcelToTellAbout,
    RecipientParcel,
    hold_on,
    parcel_for_its_recipient,
    parcels_to_tell_about,
    phones_corrected_at,
    refusal_of,
    was_refused_early,
)
from app.features.parcels.wiring import ParcelPartners, hold_parcel, more_time, refusing
from app.features.pay_on_delivery.domain.payee import Payee
from app.features.pay_on_delivery.domain.record import AnswerTimes, CodStatus
from app.features.pay_on_delivery.queries import (
    RecipientsPayment,
    payment_of_recipient,
    payments_of,
)
from app.features.pay_on_delivery.wiring import claiming, times_of_claims
from app.partners.payments import AnswerersOfSellers
from app.shared.access import Permission
from app.shared.errors import Conflict, NotFound
from app.shared.keys import KeyRing
from app.shared.uow import UnitOfWork
from easylocker_rules.custody import ParcelState

ON_ITS_WAY = ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY")
THERE = ("AT_POINT", "IN_LOCKER")
ARRIVED = ("ParcelAtPoint", "ParcelInLocker")
NOTHING_LEAVES = "FAULT"
PAYMENTS: dict[CodStatus, Payment] = {
    CodStatus.CLAIMED_PAID: "said_paid",
    CodStatus.CONFIRMED: "settled",
    CodStatus.WAIVED: "settled",
}


def _is_for_the_counter(parcel: ParcelToTellAbout) -> bool:
    is_going_there = parcel.is_with_the_seller or parcel.is_on_its_way or parcel.is_there
    return parcel.destination_location_id is not None and is_going_there


def collectors_for_the_counter(
    session: Session, parcel_ids: Collection[UUID]
) -> dict[UUID, Collector]:
    """Whom to expect at the counter instead of the recipient, for the parcels where somebody was
    named. The caller shows it only to the place that holds the parcel."""
    parcels = parcels_to_tell_about(session, parcel_ids)
    awaited = [parcel_id for parcel_id, parcel in parcels.items() if _is_for_the_counter(parcel)]
    return named_collectors(session, awaited, phones_corrected_at(session, awaited))


class ParcelsOfBuyers:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def parcel(self, parcel_id: UUID) -> SeenParcel:
        session = self._session
        found = parcel_for_its_recipient(session, parcel_id)
        if found is None:
            raise NotFound("Parcel not found.")
        places = self._places(found)
        paid = payments_of(session, [parcel_id]).get(parcel_id)
        payment: Payment = "nothing"
        if found.pay_on_delivery:
            payment = PAYMENTS.get(paid.status, "to_pay") if paid else "to_pay"
        here = places.get(found.location_id) if found.location_id else None
        expected = self._expected(parcel_id, found)
        refusal = refusal_of(session, parcel_id)
        notice = refusal_notice(session, parcel_id, refusal.refused_at) if refusal else None
        return SeenParcel(
            number=found.tracking_number,
            seller=organisation_names(session, [found.seller_id]).get(found.seller_id, ""),
            contents=found.contents,
            status=cast(ParcelState, found.status),
            goes_back=found.goes_back,
            is_in_doubt=found.status in THERE
            and (
                hold_on(session, parcel_id) is not None or is_arrival_in_doubt(session, parcel_id)
            ),
            is_code_locked=locked_since(session, parcel_id) is not None,
            place=self._place(here, found) if here else None,
            door=_door(found.address) if found.address else None,
            amount=found.pay_on_delivery,
            currency=found.currency,
            payment=payment,
            is_sealed=found.sealed_goods is not None,
            sealed_goods=found.sealed_goods,
            is_discreet=found.is_discreet,
            deadline=found.pickup_deadline if found.status in THERE else None,
            time_stands_still_since=found.time_stands_still_since,
            expected_on=expected.day if expected else None,
            is_late=expected.is_late if expected else False,
            refusal_reason=found.refusal_reason,
            refusal_in_doubt=refusal is not None and refusal.in_doubt,
            object_until=notice.object_until if notice else None,
            news=[_happening(item, places) for item in found.news],
            has_earlier_news=found.has_earlier_news,
        )

    def phone_corrected_at(self, parcel_id: UUID) -> datetime | None:
        return phones_corrected_at(self._session, [parcel_id]).get(parcel_id)

    def code(self, parcel_id: UUID) -> Code:
        found = recipient_code(self._session, parcel_id, self._now)
        parcel = parcels_to_tell_about(self._session, [parcel_id])[parcel_id]
        is_coming = parcel.is_with_the_seller or parcel.is_on_its_way
        return Code(
            status="to_come" if found.status == "none" and is_coming else found.status,
            was_told=found.was_told,
            is_another=found.is_another,
            is_for_a_place=parcel.destination_location_id is not None,
        )

    def is_refused(self, parcel_id: UUID) -> bool:
        """By themselves, or so that it goes back by now. What somebody else wrote down they can
        still say themselves, and then nobody has to ask them."""
        found = refusal_of(self._session, parcel_id)
        if found is not None:
            return found.by_recipient or found.goes_back
        return was_refused_early(self._session, parcel_id)

    def can_be_collected(self, parcel_id: UUID) -> bool:
        return _is_for_the_counter(parcels_to_tell_about(self._session, [parcel_id])[parcel_id])

    def sent(self, parcel_id: UUID) -> Sequence[SentMessage]:
        since = self.phone_corrected_at(parcel_id)
        cards = sent_to_recipient(self._session, parcel_id, since=since)
        return [SentMessage(card.kind, card.sent_at) for card in cards]

    def preferences(self, parcel_id: UUID) -> Preferences:
        phone = parcels_to_tell_about(self._session, [parcel_id])[parcel_id].phone
        usual = usual_language(self._session, self._now)
        chosen = chosen_for(self._session, phone, usual.value)
        return Preferences(
            chosen.language,
            chosen.stopped,
            frozenset(kind.value for kind in CAN_BE_STOPPED),
            chosen.saved_at,
        )

    def last_code_message(self, parcel_id: UUID, since: datetime) -> LastMessage | None:
        found = last_code_message(self._session, parcel_id, since)
        if found is None:
            return None
        return LastMessage(found.sent_at, found.outcome)

    def no_message_leaves_since(self) -> datetime | None:
        return nothing_gets_out_since(self._session)

    def _places(self, found: RecipientParcel) -> dict[UUID, DirectoryEntry]:
        wanted = {item.place for item in found.news} | {found.location_id}
        ids = [place for place in wanted if place is not None]
        return {entry.id: entry for entry in directory(self._session, ids, self._now)}

    def _place(self, entry: DirectoryEntry, found: RecipientParcel) -> Place:
        now, heard = self._now, place_last_heard_of(self._session, entry.id)
        since = out_since(self._session, entry.id)
        arrived = max((item.at for item in found.news if item.type in ARRIVED), default=None)
        return Place(
            name=entry.name,
            area=entry.area,
            landmark=entry.landmark,
            days=[
                PlaceDay(day.on, day.hours, day.is_unusual)
                for day in opening_days(entry, now, DAYS_SHOWN)
            ],
            gives_out=entry.status.upper() != NOTHING_LEAVES,
            out_since=max(since, arrived) if since and arrived else since,
            last_heard_at=heard,
            is_silent=heard is not None and was_open_for(entry, heard, NEWS_IS_OLD_AFTER, now),
        )

    def _expected(self, parcel_id: UUID, found: RecipientParcel) -> ExpectedDay | None:
        left_at = min(
            (item.at for item in found.news if item.type == "ParcelCollected"), default=None
        )
        if left_at is None or found.goes_back or found.status not in ON_ITS_WAY:
            return None
        is_out = found.status == "OUT_FOR_DELIVERY"
        return expected_day(self._session, parcel_id, left_at, self._now, is_out=is_out)


def _door(address: AddressCard) -> Door:
    return Door(address.area, ", ".join(filter(None, (address.landmark, address.text))))


def _happening(item: ParcelNews, places: dict[UUID, DirectoryEntry]) -> Happening:
    entry = places.get(item.place) if item.place else None
    spot = Spot(entry.name, entry.area) if entry else None
    return Happening(
        item.type, item.at, item.from_status, spot, item.reason, is_confirmed=not item.unconfirmed
    )


class CodesForBuyers:
    def __init__(self, uow: UnitOfWork, tools: AccessGrantTools) -> None:
        self._asking = asking_again(uow, tools)

    def send_again(self, parcel_id: UUID, count: Callable[[], None]) -> None:
        self._asking.send_again(parcel_id, count)

    def replace(self, parcel_id: UUID, reason: str) -> bool:
        return self._asking.replace(parcel_id, reason)


class RefusedParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._refusing = refusing(uow)

    def refuse(
        self, parcel_id: UUID, reason: RefusalReason, proved_by: str
    ) -> Literal["not_sent", "goes_back"]:
        return self._refusing.refuse(parcel_id, reason, proved_by)


class MoreTimeForBuyers:
    def __init__(self, uow: UnitOfWork, partners: ParcelPartners) -> None:
        self._session = uow.session
        self._command = more_time(uow, partners)

    def of(self, parcel_id: UUID) -> MoreTime:
        parcel = parcel_for_its_recipient(self._session, parcel_id)
        was_given = parcel is not None and parcel.times_extended > 0
        try:
            offer = self._command.offer(parcel_id)
        except Conflict as refusal:
            if refusal.code not in get_args(NoMoreTime):
                raise
            return MoreTime(was_given, not_possible=cast(NoMoreTime, refusal.code))
        return MoreTime(was_given, offer.last_day, offer.new_last_day, offer.times_left)

    def give(self, parcel_id: UUID, last_day: datetime) -> None:
        self._command.give(AskForMoreTime(parcel_id, last_day, "recipient_on_the_page"))


class PaymentsToSellers:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def lock(self, parcel_id: UUID) -> None:
        hold_parcel(self._uow, parcel_id)

    def of(self, parcel_id: UUID) -> SellerPayment | None:
        session, now = self._uow.session, self._uow.context.now()
        found = payment_of_recipient(session, parcel_id)
        if found is None:
            return None
        times, most_claims = times_of_claims(session, now)
        back = None
        if found.to_settle_since is not None:
            back = MoneyBack(found.to_settle_since, found.repaid_at, found.settled_at)
        return SellerPayment(
            amount=found.amount,
            currency=found.currency,
            status=found.status.value,
            pay_to=_pay_to(found.payee) if found.payee else None,
            claim=_claim(found, times),
            answered_at=found.answered_at,
            claims_left=max(most_claims - found.claims, 0),
            money_back=back,
        )

    def say_paid(self, parcel_id: UUID) -> None:
        claiming(self._uow, AnswerersOfSellers(self._uow)).paid_on_the_page(parcel_id)


def _pay_to(payee: Payee) -> PayTo:
    return PayTo(payee.kind.value, payee.public_number, payee.ends_in, payee.registered_name)


def _claim(found: RecipientsPayment, times: AnswerTimes) -> Claim | None:
    if found.status is not CodStatus.CLAIMED_PAID or found.claimed_at is None:
        return None
    return Claim(
        at=found.claimed_at,
        seller_asked_at=found.seller_asked_at,
        seller_reminded_at=found.seller_reminded_at,
        remind_at=found.claimed_at + times.remind_seller,
        wait_until=found.claimed_at + times.tell_recipient,
        support_asks_at=found.claimed_at + times.give_to_support,
        wait_ended_at=found.wait_ended_at,
    )


class NewsForRecipients:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def phone_check(self, parcel_id: UUID, check_id: UUID, wish: Wish) -> None:
        tell_phone_check(self._uow, parcel_id, check_id, MessageWish(wish.value))

    def will_not_be_sent(self, parcel_id: UUID) -> None:
        tell(self._uow, Draft(f"not_sent:{parcel_id}", Kind.NOT_SENT, About(parcel_id=parcel_id)))
        [parcel] = parcels_to_tell_about(self._uow.session, [parcel_id]).values()
        people = holders_of(self._uow.session, parcel.seller_id, Permission.USERS_MANAGE)
        for person_id in people or (None,):
            about = About(parcel_id, (), parcel.seller_id, person_id)
            tell(self._uow, Draft(f"do_not_send:{parcel_id}:{person_id}", Kind.DO_NOT_SEND, about))

    def other_collector(self, parcel_id: UUID, at: datetime) -> None:
        key = f"other_collector:{parcel_id}:{at:%Y%m%d%H%M%S%f}"
        tell(self._uow, Draft(key, Kind.OTHER_COLLECTOR, About(parcel_id=parcel_id)))


class MessagesOfRecipients:
    def __init__(self, uow: UnitOfWork, partners: MessagePartners) -> None:
        self._uow = uow
        self._partners = partners

    def choose(self, parcel_id: UUID, language: str, stopped: Collection[str]) -> None:
        kinds = [Kind(kind) for kind in stopped]
        choose_for_recipient(self._uow, self._partners, parcel_id, Language(language), kinds)


class LivePhoneChecks:
    """What a message with the code of a check is made of when it leaves."""

    def __init__(self, uow: UnitOfWork, keys: KeyRing) -> None:
        self._uow = uow
        self._keys = keys

    def live(self, check_id: UUID) -> PhoneCheck | None:
        found = live_phone_check(self._uow, self._keys, check_id, self._corrected_at)
        if found is None:
            return None
        code, works_until, language = found
        return PhoneCheck(code, works_until, Language(language) if language else None)

    def _corrected_at(self, parcel_id: UUID) -> datetime | None:
        return phones_corrected_at(self._uow.session, [parcel_id]).get(parcel_id)
