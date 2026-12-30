"""Joins messages to what they are about. It says whom to write to, what is true at the moment of
sending, and which code goes into a text."""

import logging
from collections.abc import Callable, Collection, Mapping, Sequence
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import MappingProxyType
from typing import Any
from uuid import UUID

from app.features.access_grants.domain.grant import GrantPurpose
from app.features.access_grants.queries import bundle_holder, grant_to_tell, locked_since
from app.features.access_grants.wiring import AccessGrantTools, delivering
from app.features.buyers.queries import named_collectors
from app.features.capacity.wiring import capacity_commands
from app.features.identity.ports import Codes
from app.features.identity.queries import holders_of, organisation_names
from app.features.identity.wiring import code_commands, phone_of
from app.features.locations.queries import directory
from app.features.messages.commands.sending import Later
from app.features.messages.commands.telling import Draft
from app.features.messages.ports import (
    NOT_NEEDED,
    MovingParcel,
    ParcelNews,
    PhoneCheck,
    PhoneChecks,
    SmsProvider,
    Standing,
    WaitingParcel,
)
from app.features.messages.queries import heard_by_recipients, was_sent_a_code, was_told
from app.features.messages.wiring import (
    CODES,
    NOT_DURING_A_HOLD,
    About,
    Kind,
    MessagePartners,
    ParcelNumber,
    contact_now,
    deliver,
    late_rules,
    opening_words,
    safe_name,
    telling,
)
from app.features.parcels.ports import (
    PlaceLost,
    PlaceNews,
    PutBackParcel,
    RefusedParcel,
    SealedParcel,
)
from app.features.parcels.queries import (
    ParcelToTellAbout,
    hold_on,
    on_hold_among,
    parcels_on_their_way,
    parcels_to_tell_about,
    phones_corrected_at,
    refusal_of,
    waits_that_end,
)
from app.features.parcels.wiring import hold_parcel
from app.features.pay_on_delivery.domain.record import Channel, CodStatus
from app.features.pay_on_delivery.ports import (
    MoneyToSettle,
    RecipientUpdate,
    SellerQuestion,
    SellerReminder,
)
from app.features.pay_on_delivery.queries import payments_of
from app.features.settings.queries import PICKUP_MINIMUM_NOTICE_HOURS, SqlSettingValues
from app.partners.refusals import time_to_object
from app.shared.access import Permission
from app.shared.consumers import PermanentFailure, Work
from app.shared.errors import Unavailable
from app.shared.logs import log_event
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork

logger = logging.getLogger(__name__)

LONGEST_PLACE = 24
ENDED_IN_A_HAND = ("DELIVERED", "DISPUTED")
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
OUT_OF_ORDER = ("OFFLINE", "FAULT", "SUSPENDED")
"""No time runs out at a place in one of these states."""
LAST_DAY_IS_NEAR = timedelta(hours=36)
SOMEBODY = {"en": "your seller", "sw": "muuzaji wako"}
NOBODY_NAMED: Mapping[str, Any] = {
    "shop": "EasyLocker",
    "ordered": {"en": "you ordered", "sw": "ulichoagiza"},
    "goods": None,
}
"""For a parcel whose seller asked us to name neither them nor the goods. A made-up seller would
teach people to trust names that nobody has."""
NOTHING: Mapping[str, Any] = MappingProxyType({})
A_SHOP = {"en": "the pickup shop", "sw": "duka la kuchukua"}


def _money(amount: Decimal, currency: str) -> str:
    whole = amount == amount.to_integral_value()
    return f"{currency} {amount:,.0f}" if whole else f"{currency} {amount:,.2f}"


class NoPhoneChecks:
    """Until a feature asks for them."""

    def __init__(self, uow: UnitOfWork) -> None: ...

    def live(self, check_id: UUID) -> PhoneCheck | None:
        return None


class WhatIsTrue:
    """Read again before each attempt. A message that is not true any more is not sent."""

    def __init__(
        self,
        uow: UnitOfWork,
        grant_tools: AccessGrantTools,
        sign_in_codes: Codes,
        phone_checks: PhoneChecks,
    ) -> None:
        self._uow = uow
        self._session = uow.session
        self._now = uow.context.now()
        self._grant_tools = grant_tools
        self._sign_in_codes = sign_in_codes
        self._phone_checks = phone_checks

    def of(self, message: Any) -> Standing:
        if message.kind is Kind.SIGN_IN_CODE:
            return self._sign_in_code(message)
        if message.kind is Kind.CODE_FOR_HAND_ON:
            return self._hand_on(message)
        about: About = message.about
        found = parcels_to_tell_about(self._session, [about.parcel_id]) if about.parcel_id else {}
        parcel = found.get(about.parcel_id) if about.parcel_id else None
        if about.parcel_id and parcel is None:
            return NOT_NEEDED
        if parcel is not None and self._says_too_much(message.kind, parcel.id):
            return NOT_NEEDED
        extra = self._extra(message, parcel)
        if extra is None:
            return NOT_NEEDED
        code, reads_now_in = extra.pop("code", None), extra.pop("reads_now_in", None)
        names = extra.pop("names", {})
        parcels = extra.pop("late", None) or ([parcel] if parcel else [])
        fields = {"help": contact_now(self._session, self._now).phone, **extra}
        if message.is_for_the_recipient and parcel is not None:
            numbers = self._numbers(parcels, to_recipient=True)
            is_discreet = any(one.is_discreet for one in parcels)
            named = NOBODY_NAMED if is_discreet else {"shop": self._shop(parcel)}
            return Standing(
                parcel.phone,
                code,
                {**fields, **named},
                reads_now_in=reads_now_in,
                numbers=numbers,
                names=names,
            )
        phone = phone_of(self._uow, about.person_id) if about.person_id else None
        return Standing(phone, code, fields, numbers=self._numbers(parcels))

    def _says_too_much(self, kind: Kind, parcel_id: UUID) -> bool:
        """A code is left to who gives it out: it asks as well, and keeps the message for after
        the hold. The late ones speak of several parcels, so they ask for each."""
        asks_itself = kind in CODES or kind in {Kind.LATE, Kind.LATE_TO_BUYERS}
        if kind not in NOT_DURING_A_HOLD or asks_itself:
            return False
        return hold_on(self._session, parcel_id) is not None

    def _numbers(
        self, parcels: Sequence[ParcelToTellAbout], *, to_recipient: bool = False
    ) -> Sequence[ParcelNumber]:
        """A recipient may not have the whole number yet. A corrected phone starts again."""
        if not to_recipient:
            return [ParcelNumber(parcel.id, parcel.tracking_number) for parcel in parcels]
        ids = [parcel.id for parcel in parcels]
        heard = heard_by_recipients(self._session, ids, phones_corrected_at(self._session, ids))
        return [
            ParcelNumber(
                parcel.id,
                parcel.tracking_number,
                is_new=parcel.id not in heard.whole_number,
                is_warned=parcel.id in heard.warning,
            )
            for parcel in parcels
        ]

    def _shop(self, parcel: ParcelToTellAbout) -> Any:
        names = organisation_names(self._session, [parcel.seller_id])
        return safe_name(names.get(parcel.seller_id, "")) or SOMEBODY

    def _place(self, parcel: ParcelToTellAbout) -> dict[str, Any]:
        location_id = parcel.destination_location_id
        found = directory(self._session, [location_id], self._now) if location_id else []
        if not found:
            return {}
        [place] = found
        weekly = [
            [(hours.opens, hours.closes) for hours in place.schedule.usual_hours_on(weekday)]
            for weekday in range(7)
        ]
        return {
            "place": safe_name(place.name, LONGEST_PLACE) or A_SHOP,
            "landmark": safe_name(place.landmark or "", LONGEST_PLACE) or None,
            "hours": opening_words(weekly),
        }

    def _extra(self, message: Any, parcel: ParcelToTellAbout | None) -> dict[str, Any] | None:
        """What this kind says besides. None when it is not true any more."""
        if message.about.grant_id is not None and parcel is not None:
            return self._code(message, parcel)
        if parcel is None:
            return {}
        if message.kind is Kind.PHONE_CHECK:
            return self._phone_check(UUID(message.fields["check"]))
        paid = payments_of(self._session, [parcel.id]).get(parcel.id)
        kind = message.kind
        if kind is Kind.COMING:
            return self._place(parcel) if parcel.is_on_its_way else None
        if kind is Kind.PAY_SELLER:
            is_open = paid is not None and paid.status is CodStatus.EXPECTED
            amount = _money(parcel.pay_on_delivery, parcel.currency)
            if not parcel.is_there or not is_open:
                return None
            return {"amount": amount, "sealed": "sealed" if parcel.is_sealed else None}
        if kind is Kind.LAST_DAY:
            return self._last_day(parcel)
        if kind is Kind.MORE_TIME:
            until = None if parcel.time_stands_still else parcel.pickup_deadline
            return {**self._place(parcel), "until": until} if parcel.is_there and until else None
        if kind in {Kind.LATE, Kind.LATE_TO_BUYERS}:
            return self._late(message)
        if kind is Kind.GOING_BACK:
            return {} if parcel.goes_back and not parcel.was_refused else None
        if kind in {Kind.REFUSED, Kind.REFUSED_BY_BUYER}:
            return self._refused(message, parcel.id)
        if kind is Kind.TAKEN_BY_ANOTHER:
            return self._taken_by_another(message, parcel)
        if kind is Kind.CODE_LOCKED:
            return {} if locked_since(self._session, parcel.id) else None
        if kind in {Kind.PAYMENT_ASKED, Kind.PAYMENT_REMINDER, Kind.PAYMENT_WAITS}:
            return {} if paid is not None and paid.waits_for_answer else None
        if kind is Kind.PLACE_LOST:
            return self._place_lost(parcel)
        if kind is Kind.SEALED:
            return {} if parcel.is_with_the_seller or parcel.is_on_its_way else None
        if kind in {Kind.PLACE_OUT, Kind.PLACE_BACK}:
            return self._place(parcel) if parcel.is_there else None
        return {}

    def _refused(self, message: Any, parcel_id: UUID) -> dict[str, Any] | None:
        """The time to object is counted from now, because the message may have waited."""
        refusal = refusal_of(self._session, parcel_id)
        if refusal is None:
            return None
        waits = refusal.in_doubt and not refusal.goes_back
        if message.kind is Kind.REFUSED_BY_BUYER:
            return {"doubt": "yes" if waits else None}
        by = "call" if contact_now(self._session, self._now).phone else "page"
        said: dict[str, Any] = dict.fromkeys(
            ("call", "call_by", "call_now", "page", "page_by", "page_now", "object_until")
        )
        if refusal.goes_back or (refusal.by_recipient and not waits):
            return {**said, f"{by}_now": "yes"}
        if waits:
            return {**said, by: "yes"}
        until = time_to_object(self._session, self._now, self._now)
        return {**said, f"{by}_by": until, "object_until": until}

    def _taken_by_another(self, message: Any, parcel: ParcelToTellAbout) -> dict[str, Any] | None:
        """By name only when it is the one whom the recipient named last. The shop may have read an
        earlier name, or none."""
        if parcel.status not in ENDED_IN_A_HAND:
            return None
        corrected = phones_corrected_at(self._session, [parcel.id])
        named = named_collectors(self._session, [parcel.id], corrected).get(parcel.id)
        said: dict[str, Any] = dict.fromkeys(("another", "unnamed"))
        if named is None:
            return {**said, "unnamed": "yes"}
        if message.fields["named_since_ms"] != (named.since - EPOCH) // timedelta(milliseconds=1):
            return {**said, "another": "yes"}
        return {**said, "names": {"collector": safe_name(named.name, LONGEST_PLACE)}}

    def _phone_check(self, check_id: UUID) -> dict[str, Any] | None:
        """The minutes that are left, because the message may have waited."""
        check = self._phone_checks.live(check_id)
        left = int((check.works_until - self._now).total_seconds() // 60) if check else 0
        if check is None or left <= 0:
            return None
        return {"code": check.code, "minutes": left, "reads_now_in": check.language}

    def _code(self, message: Any, parcel: ParcelToTellAbout) -> dict[str, Any] | None:
        for_a_shop = parcel.destination_location_id is not None
        if message.is_for_the_recipient and for_a_shop and not parcel.is_there:
            return None
        ready = delivering(self._uow, self._grant_tools).message_for(message.about.grant_id)
        if ready is None:
            return None
        if not message.is_for_the_recipient:
            return {"code": ready.code}
        place = self._place(parcel) if for_a_shop else {}
        until = None if parcel.time_stands_still else parcel.pickup_deadline
        return {**place, "until": until or ready.expires_at, "code": ready.code}

    def _place_lost(self, parcel: ParcelToTellAbout) -> dict[str, Any] | None:
        """Also of a parcel on the road: its seller can still speak to the buyer."""
        if capacity_commands(self._uow).holds_place(parcel.id):
            return None
        if parcel.is_with_the_seller:
            return {}
        return {**self._place(parcel), "on_the_road": "yes"} if parcel.is_on_its_way else None

    def _last_day(self, parcel: ParcelToTellAbout) -> dict[str, Any] | None:
        until = parcel.pickup_deadline
        if not parcel.is_there or parcel.time_stands_still or until is None:
            return None
        if parcel.destination_location_id is None:
            return None
        if not self._now < until <= self._now + LAST_DAY_IS_NEAR:
            return None
        place = directory(self._session, [parcel.destination_location_id], self._now)
        if any(entry.status in OUT_OF_ORDER for entry in place):
            return None
        return {**self._place(parcel), "until": until}

    def _late(self, message: Any) -> dict[str, Any] | None:
        """Only those that are still not there. The day is a later one when it has passed while
        the message waited."""
        about: About = message.about
        ids = [about.parcel_id, *about.also] if about.parcel_id else []
        found = parcels_to_tell_about(self._session, ids)
        late = [found[parcel_id] for parcel_id in ids if parcel_id in found]
        held = on_hold_among(self._session, ids)
        late = [parcel for parcel in late if parcel.is_on_its_way and parcel.id not in held]
        if not late:
            return None
        rules = late_rules(self._session, self._now)
        is_out = all(parcel.status == "OUT_FOR_DELIVERY" for parcel in late)
        soonest = rules.pace.new_day(self._now, rules.calendar, is_out=is_out)
        told: date = message.fields["day"]
        return {
            "day": max(told, soonest),
            "count": len(late) if len(late) > 1 else None,
            "late": late,
        }

    def _hand_on(self, message: Any) -> Standing:
        ready = delivering(self._uow, self._grant_tools).message_for_bundle(message.about.grant_id)
        phone = phone_of(self._uow, message.about.person_id)
        if ready is None:
            return NOT_NEEDED
        return Standing(phone, ready.code, {"number": ready.parcels})

    def _sign_in_code(self, message: Any) -> Standing:
        """Made when it is first sent. A second provider sends the same one."""
        person_id = message.about.person_id
        commands = code_commands(self._uow, self._sign_in_codes)
        if "made" in message.fields:
            made = commands.again(person_id, UUID(message.fields["made"]))
        else:
            made = commands.issue(person_id, datetime.fromisoformat(message.fields["asked"]))
        if made is None:
            return NOT_NEEDED
        minutes = int(made.valid_for.total_seconds() // 60)
        return Standing(made.phone, made.code, {"minutes": minutes, "made": str(made.id)})


class ParcelStories:
    """The parcels' side of what is announced by itself."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._session = uow.session

    def news(self, parcel_id: UUID) -> ParcelNews | None:
        parcel = parcels_to_tell_about(self._session, [parcel_id]).get(parcel_id)
        if parcel is None:
            return None
        paid = payments_of(self._session, [parcel_id]).get(parcel_id)
        return ParcelNews(
            parcel_id,
            parcel.seller_id,
            parcel.is_on_its_way,
            parcel.is_there,
            parcel.goes_back,
            paid is not None and paid.status is CodStatus.EXPECTED,
        )

    def was_told(self, parcel_id: UUID) -> bool:
        return was_told(self._session, parcel_id)

    def last_days(self, now: datetime, until: datetime) -> Sequence[WaitingParcel]:
        return [WaitingParcel(**vars(wait)) for wait in waits_that_end(self._session, now, until)]

    def on_the_way(self) -> Sequence[MovingParcel]:
        now = self._uow.context.now()
        return [MovingParcel(**vars(item)) for item in parcels_on_their_way(self._session, now)]

    def people_to_tell(self, seller_id: UUID) -> Sequence[UUID]:
        return _people_of(self._uow, seller_id)


def _people_of(
    uow: UnitOfWork, seller_id: UUID, permission: Permission = Permission.USERS_MANAGE
) -> Sequence[UUID]:
    """Those who run the seller's account, or who may do this for the seller."""
    return holders_of(uow.session, seller_id, permission)


NOBODY: Sequence[UUID | None] = (None,)
"""A message for nobody reaches nobody, and that becomes a task for support instead of silence."""


class RecipientsOfParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session

    def phone_of(self, parcel_id: UUID) -> Secret | None:
        parcel = parcels_to_tell_about(self._session, [parcel_id]).get(parcel_id)
        return parcel.phone if parcel else None

    def corrected_at(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, datetime]:
        return phones_corrected_at(self._session, parcel_ids)


SELLERS_CODES = {
    GrantPurpose.COLLECT: Kind.CODE_FOR_PICK_UP,
    GrantPurpose.RETURN: Kind.CODE_FOR_RETURN,
}


class QueuedCodes:
    """Access grants say when a code is ready: for a shop, once the parcel is there."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._session = uow.session

    def code_ready(self, grant_id: UUID, *, event_id: UUID) -> None:
        grant = grant_to_tell(self._session, grant_id)
        parcel = (
            parcels_to_tell_about(self._session, [grant.parcel_id]).get(grant.parcel_id)
            if grant
            else None
        )
        if grant is None or parcel is None:
            return
        if grant.purpose is GrantPurpose.HANDOVER:
            self._to_recipient(parcel, grant_id, event_id)
        elif grant.purpose in SELLERS_CODES:
            kind = SELLERS_CODES[grant.purpose]
            for person_id in _people_of(self._uow, parcel.seller_id) or NOBODY:
                about = About(parcel.id, (), parcel.seller_id, person_id, grant_id)
                telling(self._uow).tell_code(kind, about, event_id)
        else:
            log_event(
                logger, logging.WARNING, "message.no_text_for_purpose", purpose=grant.purpose.value
            )

    def _to_recipient(self, parcel: ParcelToTellAbout, grant_id: UUID, event_id: UUID) -> None:
        for_a_shop = parcel.destination_location_id is not None
        if was_sent_a_code(self._session, parcel.id, besides=grant_id):
            kind = Kind.CODE_REPLACED
        else:
            kind = Kind.CODE_AT_SHOP if for_a_shop else Kind.CODE_FOR_DOOR
        about = About(parcel.id, (), parcel.seller_id, None, grant_id)
        telling(self._uow).tell_code(kind, about, event_id)

    def bundle_ready(self, bundle: UUID, *, event_id: UUID) -> None:
        colleague = bundle_holder(self._session, bundle)
        if colleague is not None:
            about = About(person_id=colleague, grant_id=bundle)
            telling(self._uow).tell_code(Kind.CODE_FOR_HAND_ON, about, event_id)

    def locked(self, parcel_id: UUID, *, event_id: UUID) -> None:
        telling(self._uow).tell(
            Draft(f"code_locked:{event_id}", Kind.CODE_LOCKED, About(parcel_id=parcel_id))
        )


class QueuedSignInMessages:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def code_asked(self, user_id: UUID, requested_at: datetime, *, event_id: UUID) -> None:
        telling(self._uow).tell(
            Draft(
                f"sign_in:{event_id}",
                Kind.SIGN_IN_CODE,
                About(person_id=user_id),
                {"asked": requested_at.isoformat()},
            )
        )

    def notice_due(self, user_id: UUID, notice: Any, *, event_id: UUID) -> None:
        telling(self._uow).tell(
            Draft(f"notice:{event_id}", Kind(notice.value), About(person_id=user_id))
        )


GOODS = {
    "COSMETICS": {"en": "cosmetics", "sw": "vipodozi"},
    "UNDERWEAR": {"en": "underwear", "sw": "nguo za ndani"},
    "FOOD_SUPPLEMENTS": {"en": "food supplements", "sw": "virutubisho"},
    "HYGIENE": {"en": "hygiene goods", "sw": "bidhaa za usafi"},
}
REFUSED_BECAUSE = {
    "NOT_ORDERED": {"en": "not what they ordered", "sw": "si alichoagiza"},
    "DAMAGED": {"en": "it is damaged", "sw": "kimeharibika"},
    "CHANGED_MIND": {"en": "they do not want it now", "sw": "hakitaki tena"},
    "NOT_SAID": {"en": "they gave no reason", "sw": "hakutoa sababu"},
}


class QueuedParcelNotices:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def place_lost(self, notice: PlaceLost, *, event_id: UUID) -> None:
        self._to_seller(notice.seller_id, notice.parcel_id, Kind.PLACE_LOST, event_id)

    def refused(self, notice: RefusedParcel, *, event_id: UUID) -> None:
        reason = {"reason": REFUSED_BECAUSE[notice.reason]}
        self._to_recipient(notice.parcel_id, Kind.REFUSED, event_id)
        self._to_seller(notice.seller_id, notice.parcel_id, Kind.REFUSED_BY_BUYER, event_id, reason)

    def put_back(self, notice: PutBackParcel, *, event_id: UUID) -> None:
        self._to_recipient(notice.parcel_id, Kind.PUT_BACK, event_id)

    def sealed(self, notice: SealedParcel, *, event_id: UUID) -> None:
        fields = {"goods": GOODS[notice.goods]}
        self._to_recipient(notice.parcel_id, Kind.SEALED, event_id, fields)

    def place_news(self, news: PlaceNews, *, event_id: UUID) -> None:
        if news.collect_by is None:
            self._to_recipient(news.parcel_id, Kind.PLACE_OUT, event_id)
        else:
            until = {"until": news.collect_by}
            self._to_recipient(news.parcel_id, Kind.PLACE_BACK, event_id, until)

    def taken_by_another(
        self, parcel_id: UUID, at: datetime, named_since_ms: int | None, *, event_id: UUID
    ) -> None:
        said = {"at": at, "named_since_ms": named_since_ms}
        self._to_recipient(parcel_id, Kind.TAKEN_BY_ANOTHER, event_id, said)

    def more_time(self, parcel_id: UUID, *, event_id: UUID) -> None:
        self._to_recipient(parcel_id, Kind.MORE_TIME, event_id)

    def _to_recipient(
        self, parcel_id: UUID, kind: Kind, event_id: UUID, fields: Mapping[str, Any] = NOTHING
    ) -> None:
        draft = Draft(f"{kind.value}:{event_id}", kind, About(parcel_id=parcel_id), fields)
        telling(self._uow).tell(draft)

    def _to_seller(
        self,
        seller_id: UUID,
        parcel_id: UUID,
        kind: Kind,
        event_id: UUID,
        fields: Mapping[str, Any] = NOTHING,
    ) -> None:
        for person_id in _people_of(self._uow, seller_id) or NOBODY:
            about = About(parcel_id, (), seller_id, person_id)
            draft = Draft(f"{kind.value}:{event_id}:{person_id}", kind, about, fields)
            telling(self._uow).tell(draft)


class NotTakenYet(Unavailable):
    """No provider took the message. The caller tries again."""


UPDATES = {
    CodStatus.CONFIRMED: Kind.PAYMENT_CAME,
    CodStatus.DISPUTED: Kind.PAYMENT_NOT_FOUND,
    CodStatus.WAIVED: Kind.PAYMENT_WAIVED,
}


class PaymentMessages:
    """What pay on delivery says. A question to the seller is sent at once, because the record
    states when a provider took it."""

    def __init__(
        self, work: Work, partners: MessagePartners, providers: Callable[[], Sequence[SmsProvider]]
    ) -> None:
        self._work = work
        self._partners = partners
        self._providers = providers

    def ask_seller(
        self, notice: SellerQuestion, *, message_id: UUID, timeout: timedelta
    ) -> Channel | None:
        about = About(notice.parcel_id, (), notice.seller_id, notice.person_id)
        fields = {
            "amount": _money(notice.expected.amount, notice.expected.currency),
            "till": notice.paid_to[-2:] if notice.paid_to else None,
            "said_at": notice.made_at if notice.was_heard_late else None,
        }
        draft = Draft(f"payment_asked:{message_id}", Kind.PAYMENT_ASKED, about, fields)
        return self._send_now(draft)

    def remind_seller(
        self, notice: SellerReminder, *, message_id: UUID, timeout: timedelta
    ) -> Channel | None:
        with self._work.unit_of_work() as uow:
            people = _people_of(uow, notice.seller_id, Permission.PAY_ON_DELIVERY_ANSWER)
        amount = _money(notice.expected.amount, notice.expected.currency)
        first, others = (people[0], people[1:]) if people else (None, [])
        about = About(notice.parcel_id, (), notice.seller_id, first)
        with self._work.unit_of_work() as uow:
            for person_id in others:
                self._tell(uow, Kind.PAYMENT_REMINDER, about, message_id, person_id, amount)
        key = f"payment_reminder:{message_id}:{first}"
        return self._send_now(Draft(key, Kind.PAYMENT_REMINDER, about, {"amount": amount}))

    def update_recipient(
        self, notice: RecipientUpdate, *, message_id: UUID, timeout: timedelta
    ) -> None:
        waiting = Kind.PAYMENT_WAIT_ENDED if notice.wait_is_over else Kind.PAYMENT_WAITS
        kind = UPDATES.get(notice.status, waiting)
        with self._work.unit_of_work() as uow:
            about = About(parcel_id=notice.parcel_id)
            telling(uow).tell(Draft(f"{kind.value}:{message_id}", kind, about))

    def tell_seller_to_settle(
        self, notice: MoneyToSettle, *, message_id: UUID, timeout: timedelta
    ) -> None:
        amount = _money(notice.expected.amount, notice.expected.currency)
        about = About(notice.parcel_id, (), notice.seller_id)
        with self._work.unit_of_work() as uow:
            answers = Permission.PAY_ON_DELIVERY_ANSWER
            for person_id in _people_of(uow, notice.seller_id, answers) or NOBODY:
                self._tell(uow, Kind.MONEY_TO_PAY_BACK, about, message_id, person_id, amount)

    def tell_recipient_of_settlement(
        self, notice: MoneyToSettle, *, message_id: UUID, timeout: timedelta
    ) -> None:
        kind = Kind.MONEY_SAID_REPAID if notice.said_repaid else Kind.MONEY_TO_COME_BACK
        with self._work.unit_of_work() as uow:
            about = About(parcel_id=notice.parcel_id)
            telling(uow).tell(Draft(f"{kind.value}:{message_id}", kind, about))

    def _tell(
        self,
        uow: UnitOfWork,
        kind: Kind,
        about: About,
        event_id: UUID,
        person_id: UUID | None,
        amount: str,
    ) -> None:
        theirs = About(about.parcel_id, (), about.seller_id, person_id)
        key = f"{kind.value}:{event_id}:{person_id}"
        telling(uow).tell(Draft(key, kind, theirs, {"amount": amount}))

    def _send_now(self, draft: Draft) -> Channel:
        with self._work.unit_of_work() as uow:
            told = telling(uow)
            message_id = told.tell(draft, caller_sends=True) or told.asked_before(draft.key)
        if message_id is None:
            raise NotTakenYet
        step = deliver(self._work, self._partners, self._providers(), message_id)
        if isinstance(step, Later):
            raise NotTakenYet
        if not step.taken:
            raise PermanentFailure("this message reached nobody")
        return Channel.SMS


def heard_late(uow: UnitOfWork, parcel_id: UUID) -> None:
    """Nobody can collect what they have not heard of, so they get the shortest notice from now."""
    held = hold_parcel(uow, parcel_id)
    if held is not None:
        hours = SqlSettingValues(uow.session).value(PICKUP_MINIMUM_NOTICE_HOURS, uow.context.now())
        held.leave_time_to_collect(timedelta(hours=hours))
