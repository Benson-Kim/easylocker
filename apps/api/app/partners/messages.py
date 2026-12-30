"""Joins messages to what they are about. It says whom to write to, what is true at the moment of
sending, and which code goes into a text."""

import logging
from collections.abc import Callable, Collection, Mapping, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import MappingProxyType
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.domain.grant import GrantPurpose
from app.features.access_grants.queries import bundle_holder, grant_to_tell, locked_since
from app.features.access_grants.wiring import AccessGrantTools, delivering
from app.features.capacity.wiring import capacity_commands
from app.features.custody.domain.exception import CustodyException
from app.features.custody.domain.objection import RECIPIENT_OBJECTS, SELLER_DID_NOT_ASK, Answer
from app.features.custody.domain.our_word import DeliveredByOurWord
from app.features.custody.queries import our_word_on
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
    EARLIER,
    About,
    Kind,
    MessagePartners,
    ParcelNumber,
    contact_now,
    deliver,
    late_rules,
    opening_words,
    quiet_hours,
    safe_name,
    telling,
)
from app.features.number_changes.queries import (
    change_on_its_way,
    last_change_of,
    phone_before,
    seller_to_ask,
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
    parcels_on_their_way,
    parcels_to_tell_about,
    phones_corrected_at,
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
from app.features.settings.queries import (
    PICKUP_MINIMUM_NOTICE_HOURS,
    RECIPIENTS_OBJECT_WITHIN_HOURS,
    SqlSettingValues,
)
from app.shared.access import Permission
from app.shared.consumers import PermanentFailure, Work
from app.shared.errors import Unavailable
from app.shared.logs import log_event
from app.shared.open_hours import open_time_from
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork

logger = logging.getLogger(__name__)

LONGEST_PLACE = 24
OUT_OF_ORDER = ("OFFLINE", "FAULT", "SUSPENDED")
"""No time runs out at a place in one of these states."""
LAST_DAY_IS_NEAR = timedelta(hours=36)
SOMEBODY = {"en": "your seller", "sw": "muuzaji wako"}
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
        extra = self._extra(message, parcel)
        if extra is None:
            return NOT_NEEDED
        code, reads_now_in = extra.pop("code", None), extra.pop("reads_now_in", None)
        parcels = extra.pop("late", None) or ([parcel] if parcel else [])
        fields = {"help": contact_now(self._session, self._now).phone, **extra}
        if message.is_for_the_recipient and parcel is not None:
            fields = {"shop": self._shop(parcel), **fields}
            if EARLIER in message.fields:
                before = phone_before(self._session, UUID(message.fields[EARLIER]))
                return Standing(before, None, fields, numbers=self._numbers(parcels))
            numbers = self._numbers(parcels, to_recipient=True)
            return Standing(parcel.phone, code, fields, reads_now_in=reads_now_in, numbers=numbers)
        phone = phone_of(self._uow, about.person_id) if about.person_id else None
        return Standing(phone, code, fields, numbers=self._numbers(parcels))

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
        if kind is Kind.CODE_LOCKED:
            return {} if locked_since(self._session, parcel.id) else None
        if kind in {Kind.PAYMENT_ASKED, Kind.PAYMENT_REMINDER, Kind.PAYMENT_WAITS}:
            return {} if paid is not None and paid.waits_for_answer else None
        if kind is Kind.PLACE_LOST:
            return self._place_lost(parcel)
        if kind is Kind.SEALED:
            return {} if parcel.is_with_the_seller or parcel.is_on_its_way else None
        if kind in {Kind.NUMBER_WILL_CHANGE, Kind.BUYERS_NUMBER_CHANGES}:
            change = change_on_its_way(self._session, parcel.id)
            return {"until": change.takes_effect_at} if change else None
        if kind is Kind.ASK_ABOUT_NUMBER:
            asked = seller_to_ask(self._session, UUID(message.fields["change"]))
            return {} if asked else None
        if kind is Kind.WE_WROTE_YOU_HAVE_IT:
            word = our_word_on(self._session, parcel.id)
            return {"until": word.object_until} if word and word.is_open(self._now) else None
        if kind in {Kind.PLACE_OUT, Kind.PLACE_BACK}:
            return self._place(parcel) if parcel.is_there else None
        return {}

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
        late = [parcel for parcel in late if parcel.is_on_its_way]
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
        since = phones_corrected_at(self._session, [parcel.id]).get(parcel.id)
        if was_sent_a_code(self._session, parcel.id, besides=grant_id, since=since):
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


def number_will_change_key(change_id: UUID) -> str:
    return f"number_will_change:{change_id}"


class QueuedNumberNotices:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def seller_is_asked(self, parcel_id: UUID, seller_id: UUID, change_id: UUID) -> None:
        self._to_seller(seller_id, parcel_id, Kind.ASK_ABOUT_NUMBER, change_id)

    def number_will_change(self, parcel_id: UUID, change_id: UUID) -> None:
        parcel = parcels_to_tell_about(self._uow.session, [parcel_id])[parcel_id]
        key, about = number_will_change_key(change_id), About(parcel_id=parcel_id)
        telling(self._uow).tell(Draft(key, Kind.NUMBER_WILL_CHANGE, about))
        self._to_seller(parcel.seller_id, parcel_id, Kind.BUYERS_NUMBER_CHANGES, change_id)

    def _to_seller(self, seller_id: UUID, parcel_id: UUID, kind: Kind, change_id: UUID) -> None:
        for person_id in _people_of(self._uow, seller_id, Permission.PARCELS_BOOK) or NOBODY:
            about = About(parcel_id, (), seller_id, person_id)
            key, fields = f"{kind.value}:{change_id}:{person_id}", {"change": str(change_id)}
            telling(self._uow).tell(Draft(key, kind, about, fields))


FOUND_FOR_THE_RECIPIENT = {
    Answer.RECORD_FOUND: {
        "en": "a record shows that it was given out with your code.",
        "sw": "rekodi inaonyesha kilitolewa kwa msimbo wako.",
    },
    Answer.TAKER_DESCRIBED: {
        "en": "the shop could describe who took it. That was not you? Tell us.",
        "sw": "duka limeeleza aliyekichukua. Si wewe? Tuambie.",
    },
    Answer.FOUND_ELSEWHERE: {
        "en": "you were right, and we found it. You get a new code.",
        "sw": "ulikuwa sahihi, tumekipata. Utapata msimbo mpya.",
    },
    Answer.OUR_MISTAKE: {
        "en": "you were right, it was our mistake. You get a new code.",
        "sw": "ulikuwa sahihi, kosa lilikuwa letu. Utapata msimbo mpya.",
    },
    Answer.NOT_FOUND: {
        "en": "we do not know where it is, and look for it.",
        "sw": "hatujui kiko wapi, na tunakitafuta.",
    },
}
FOUND_FOR_OTHERS = {
    Answer.RECORD_FOUND: {
        "en": "a record of your phone or shop shows that you took it.",
        "sw": "rekodi ya simu au duka lako inaonyesha ulikichukua.",
    },
    Answer.SEEN_THERE: {
        "en": "it was seen with you after you wrote to us.",
        "sw": "kilionekana kwako baada ya kutuambia.",
    },
    Answer.FOUND_ELSEWHERE: {
        "en": "you were right, it was somewhere else.",
        "sw": "ulikuwa sahihi, kilikuwa mahali pengine.",
    },
    Answer.OUR_MISTAKE: {
        "en": "you were right, it was our mistake.",
        "sw": "ulikuwa sahihi, kosa lilikuwa letu.",
    },
    Answer.NOT_FOUND: {
        "en": "nobody knows where it is. We look for it, and you pay nothing for it.",
        "sw": "hakuna anayejua kiko wapi. Tunakitafuta, na hulipi chochote.",
    },
    Answer.YOUR_SHOP_ASKED: {
        "en": "somebody of your shop asked us to send it back.",
        "sw": "mtu wa duka lako alituomba tukirudishe.",
    },
    Answer.NOBODY_ASKED: {
        "en": "you were right, nobody asked for it. It was our mistake.",
        "sw": "ulikuwa sahihi, hakuna aliyeomba. Kosa lilikuwa letu.",
    },
}


class NewsOfOurWord:
    """What our staff wrote down without a device, told to whoever it is about."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def you_have_it(self, word: DeliveredByOurWord) -> None:
        kind, about = Kind.WE_WROTE_YOU_HAVE_IT, About(parcel_id=word.parcel_id)
        told = telling(self._uow)
        told.tell(Draft(f"{kind.value}:{word.id}", kind, about))
        change = last_change_of(self._uow.session, word.parcel_id)
        if change is not None:
            key = f"{kind.value}:{word.id}:{change}"
            told.tell(Draft(key, kind, about, {EARLIER: str(change)}))

    def what_we_found(self, task: CustodyException) -> None:
        if task.answer is None or task.parcel_id is None:
            return
        if task.detail == RECIPIENT_OBJECTS:
            self._tell(task, Kind.WHAT_WE_FOUND, None, FOUND_FOR_THE_RECIPIENT)
        elif task.detail == SELLER_DID_NOT_ASK:
            parcel = parcels_to_tell_about(self._uow.session, [task.parcel_id])[task.parcel_id]
            theirs = _people_of(self._uow, parcel.seller_id, Permission.PARCELS_RETURN)
            for person_id in theirs or NOBODY:
                self._tell(task, Kind.WHAT_WE_FOUND_FOR_YOU, person_id, FOUND_FOR_OTHERS)
        else:
            self._tell(task, Kind.WHAT_WE_FOUND_FOR_YOU, task.person_id, FOUND_FOR_OTHERS)

    def goes_on(self, parcel_id: UUID) -> None:
        heard_late(self._uow, parcel_id)

    def _tell(
        self,
        task: CustodyException,
        kind: Kind,
        person_id: UUID | None,
        sentences: Mapping[Answer, Mapping[str, str]],
    ) -> None:
        if task.answer is None:
            return
        about = About(task.parcel_id, (), None, person_id)
        fields = {"answer": sentences[task.answer]}
        telling(self._uow).tell(Draft(f"{kind.value}:{task.id}:{person_id}", kind, about, fields))


class TimeToObject:
    """Only the hours count in which somebody answers the phone."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def until(self, now: datetime) -> datetime:
        hours = SqlSettingValues(self._session).value(RECIPIENTS_OBJECT_WITHIN_HOURS, now)
        desk = contact_now(self._session, now)
        return open_time_from(
            now,
            hours * 60,
            opens=desk.opens_hour,
            closes=desk.closes_hour,
            zone=quiet_hours(self._session, now).zone,
        )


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
