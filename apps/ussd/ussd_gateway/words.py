"""What the screens say. The Swahili is a draft until a reviewer has read it. A screen has 160
letters, and whatever is longer would be cut or split by the network."""

from collections.abc import Sequence
from dataclasses import dataclass
from types import MappingProxyType

from app.features.messages.wiring import Language, septets

LONGEST_SCREEN = 160

WORDS = MappingProxyType(
    {
        "start": ("EasyLocker", "EasyLocker"),
        "menu.is_it_ours": ("Is this SMS real?", "Je, SMS hii ni ya kweli?"),
        "menu.paid": ("A buyer says they paid", "Mnunuzi anasema amelipa"),
        "menu.language": ("Kiswahili", "English"),
        "help": ("Help {phone}", "Msaada {phone}"),
        "back": ("0 Back", "0 Rudi"),
        "sent.title": ("We sent this phone:", "Tulituma kwa simu hii:"),
        "sent.none": (
            "We sent nothing to this phone in the last {days} days.",
            "Hatukutuma chochote kwa simu hii kwa siku {days} zilizopita.",
        ),
        "sent.never": (
            "We never ask for a PIN, a code or money by link.",
            "Hatuulizi PIN, msimbo wala pesa kwa link.",
        ),
        "sent.code": ("a code", "msimbo"),
        "sent.parcel": ("parcel news", "habari za kifurushi"),
        "sent.money": ("about a payment", "kuhusu malipo"),
        "sent.account": ("about your account", "kuhusu akaunti"),
        "paid.which": ("Who paid? Choose the parcel", "Nani amelipa? Chagua kifurushi"),
        "paid.more": ("More in EasyLocker on the web", "Zaidi kwenye EasyLocker mtandaoni"),
        "paid.none": (
            "No buyer says now that they paid you. When one does, you get an SMS.",
            "Hakuna mnunuzi anayesema amekulipa sasa. Akisema, utapata SMS.",
        ),
        "paid.sure": (
            "Parcel {parcel}: {amount} to your number ending {payee}. Look in your own M-Pesa.",
            "Kifurushi {parcel}: {amount} kwa nambari yako inayoishia {payee}. Tazama M-Pesa yako.",
        ),
        "paid.sure_no_payee": (
            "Parcel {parcel}: {amount}. Look in your own M-Pesa.",
            "Kifurushi {parcel}: {amount}. Tazama M-Pesa yako.",
        ),
        "paid.yes": ("1 It has come", "1 Zimefika"),
        "paid.no": ("2 It has not come", "2 Hazijafika"),
        "paid.came": (
            "Thank you. {amount} for parcel {parcel} has come. The buyer can have it now. We"
            " confirm it by SMS.",
            "Asante. {amount} za kifurushi {parcel} zimefika. Mnunuzi anaweza kukichukua. Tutatuma"
            " SMS.",
        ),
        "paid.did_not_come": (
            "Thank you. We tell the buyer that {amount} for parcel {parcel} has not come. We"
            " confirm it by SMS.",
            "Asante. Tutamwambia mnunuzi kuwa {amount} za kifurushi {parcel} hazijafika. Tutatuma"
            " SMS.",
        ),
        "over": ("This took too long. Dial again.", "Muda umeisha. Piga tena."),
        "too_many": (
            "Too many calls from this phone. Try again later.",
            "Simu nyingi mno kutoka namba hii. Jaribu baadaye.",
        ),
        "changed": (
            "Somebody answered this already, or it has changed. Dial again to see it.",
            "Tayari imejibiwa au imebadilika. Piga tena uone.",
        ),
        "not_now": ("That is not possible now.", "Haiwezekani sasa."),
        "nobody": (
            "The network does not tell us your number, so we cannot help you here.",
            "Mtandao hautuambii namba yako, kwa hivyo hatuwezi kukusaidia hapa.",
        ),
        "broken": (
            "Something went wrong on our side. Dial again to see where things stand. Reference"
            " {reference}",
            "Kuna hitilafu kwetu. Piga tena uone hali ilivyo. Kumbukumbu {reference}",
        ),
    }
)


@dataclass(frozen=True)
class Extra:
    """A line that goes when there is no room, the last one first."""

    text: str


Line = str | Extra


def say(language: Language, name: str, **fields: object) -> str:
    english, swahili = WORDS[name]
    return (swahili if language is Language.SWAHILI else english).format(**fields)


def screen(lines: Sequence[Line]) -> str:
    kept = list(lines)
    while True:
        text = "\n".join(line.text if isinstance(line, Extra) else line for line in kept)
        extra = [line for line in kept if isinstance(line, Extra)]
        if septets(text) <= LONGEST_SCREEN or not extra:
            return text
        kept.remove(extra[-1])
