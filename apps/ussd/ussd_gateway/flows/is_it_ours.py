from datetime import timedelta
from zoneinfo import ZoneInfo

from app.features.identity.queries import person_with
from app.features.messages.wiring import in_words, last_sent_to_phone
from app.features.parcels.queries import parcels_sent_to
from ussd_gateway.flows.my_parcels import BOOKED_WITHIN
from ussd_gateway.turn import Shown, Turn
from ussd_gateway.words import Extra, Line

LOOKS_BACK = timedelta(days=14)
SHOWN = 3
ZONE = ZoneInfo("Africa/Nairobi")

CODES = {"code_at_shop", "code_for_door", "code_replaced", "code_for_pick_up", "code_for_return"}
CODES |= {"code_for_hand_on", "sign_in_code", "phone_check"}
MONEY = {"pay_seller", "fee_returned", "answered_by_menu"}
ACCOUNT = {"password_changed", "email_not_accepted", "till_changed", "phone_on_hold"}
ACCOUNT |= {"terms_will_change", "emergency_admin", "many_parcels", "new_approver"}
ACCOUNT |= {"way_in_searched", "many_phone_checks"}


def sort_of(kind: str) -> str:
    """Enough to compare with the SMS in somebody's hand, and nothing that it says."""
    if kind in CODES:
        return "code"
    if kind in MONEY or kind.startswith(("payment_", "money_")):
        return "money"
    return "account" if kind in ACCOUNT else "parcel"


def show(turn: Turn) -> Shown:
    now, database = turn.uow.context.now(), turn.uow.session
    phone = turn.phone.reveal()
    sent = last_sent_to_phone(
        turn.uow,
        turn.messages,
        parcels_sent_to(database, phone, now - BOOKED_WITHIN),
        person_with(database, phone),
        now - LOOKS_BACK,
        SHOWN,
    )
    never: tuple[Line, ...] = (turn.say("sent.never"), *turn.help())
    if not sent:
        return Shown((turn.say("sent.none", days=LOOKS_BACK.days), *never))
    lines = [
        f"{in_words(item.sent_at, turn.language, ZONE)} {turn.say(f'sent.{sort_of(item.kind)}')}"
        for item in sent
    ]
    first, *others = lines
    return Shown((turn.say("sent.title"), first, *map(Extra, others), *never))
