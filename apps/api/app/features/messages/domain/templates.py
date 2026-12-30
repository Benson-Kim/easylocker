"""What the messages say. The Swahili is a draft until a reviewer has read it.

A message has one part where that is possible: optional pieces are left out, the least important
first, until it fits. No text holds a link, and none holds both a code and an amount.

The first text that a recipient gets about a parcel holds its whole number, because the page asks
for it, and says that we never send payment links. When that has no room, the next text says it. A
text with their code holds the whole number as well when that fits, and optional pieces make room.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from types import MappingProxyType
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.messages.domain.kinds import COLLECTION_CODES, Kind, Language, Wish
from app.features.messages.domain.numbers import ParcelNumber, namings
from app.features.messages.domain.wording import parts_of

EN, SW = Language.ENGLISH, Language.SWAHILI
LAST = 9
DAYS = MappingProxyType(
    {
        EN: ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
        SW: ("Jumatatu", "Jumanne", "Jumatano", "Alhamisi", "Ijumaa", "Jumamosi", "Jumapili"),
    }
)
MONTHS = MappingProxyType(
    {
        EN: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        SW: ["Jan", "Feb", "Mac", "Apr", "Mei", "Jun", "Jul", "Ago", "Sep", "Okt", "Nov", "Des"],
    }
)


@dataclass(frozen=True)
class Piece:
    """`leave_out` orders the optional pieces: 1 goes first. A piece also goes when one of its
    fields is empty. `only_with` and `only_without` choose between two ways to say it."""

    text: str
    leave_out: int | None = None
    only_with: str | None = None
    only_without: str | None = None


@dataclass(frozen=True)
class Template:
    version: int
    pieces: Mapping[Language, Sequence[Piece]]


class MissingField(Exception):
    """A programming error: a message was asked for without what it has to say."""


def _t(
    english: Sequence[Piece | str], swahili: Sequence[Piece | str], version: int = 1
) -> Template:
    def pieces(given: Sequence[Piece | str]) -> tuple[Piece, ...]:
        return tuple(Piece(item) if isinstance(item, str) else item for item in given)

    return Template(version, MappingProxyType({EN: pieces(english), SW: pieces(swahili)}))


def _help(english: str = "Questions?", swahili: str = "Maswali?", leave_out: int = 2) -> Any:
    return (
        Piece(f" {english} {{help}}", leave_out),
        Piece(f" {swahili} {{help}}", leave_out),
    )


_HELP_EN, _HELP_SW = _help()
_NO_LINKS = MappingProxyType({EN: " We never send payment links.", SW: " Hatutumi link za malipo."})
_NOT_YOURS_EN, _NOT_YOURS_SW = _help("Not yours?", "Si chako?")
_NOT_YOU_EN, _NOT_YOU_SW = _help("Not you? Call", "Si wewe? Piga", 1)

WISHES: Mapping[Wish, Mapping[str, str]] = MappingProxyType(
    {
        Wish.OTHER_COLLECTOR: {"en": "let somebody else collect", "sw": "mtu mwingine achukue"},
        Wish.OTHER_PLACE: {"en": "change the place of", "sw": "kubadilisha mahali pa"},
        Wish.REFUSE: {"en": "refuse", "sw": "kukataa"},
        Wish.SEE: {"en": "see", "sw": "kuona"},
    }
)
"""Each goes on with the parcel. Whoever is talked into reading a code aloud sees what it does."""

TEMPLATES: Mapping[Kind, Template] = MappingProxyType(
    {
        Kind.COMING: _t(
            [
                "{shop}: parcel {parcel}",
                Piece(" for you", only_without="ordered"),
                " is on its way",
                Piece(" to {place}", only_with="place"),
                ".",
                Piece(" See on our page who sent it.", 4, only_with="ordered"),
                Piece(" You get your code when it is there.", 3, only_with="place"),
                Piece(" You get your code before the rider comes.", 3, only_without="place"),
                Piece(_NO_LINKS[EN], 1),
                _NOT_YOURS_EN,
            ],
            [
                "{shop}: kifurushi {parcel}",
                Piece(" chako", only_without="ordered"),
                " kiko njiani",
                Piece(" kwenda {place}", only_with="place"),
                ".",
                Piece(" Aliyekituma yuko kwenye ukurasa wetu.", 4, only_with="ordered"),
                Piece(" Utapata msimbo kikifika.", 3, only_with="place"),
                Piece(" Utapata msimbo kabla ya rider kufika.", 3, only_without="place"),
                Piece(_NO_LINKS[SW], 1),
                _NOT_YOURS_SW,
            ],
        ),
        Kind.CODE_AT_SHOP: _t(
            [
                "{shop}: parcel {parcel} is at {place}",
                Piece(", {landmark}", 3),
                ".",
                Piece(" Open {hours}.", 4),
                " Collect by {until}. Code {code}.",
                Piece(" Give it only at the counter.", 2),
                Piece(" Help {help}", 1),
            ],
            [
                "{shop}: kifurushi {parcel} kiko {place}",
                Piece(", {landmark}", 3),
                ".",
                Piece(" Wazi {hours}.", 4),
                " Chukua kabla ya {until}. Msimbo {code}.",
                Piece(" Utoe kaunta tu.", 2),
                Piece(" Msaada {help}", 1),
            ],
        ),
        Kind.CODE_FOR_DOOR: _t(
            [
                "{shop}: your code for parcel {parcel} is {code}.",
                " Give it to the rider only when the parcel is in front of you.",
                Piece(" We never call to ask for it.", 2),
                Piece(" Help {help}", 1),
            ],
            [
                "{shop}: msimbo wa kifurushi {parcel} ni {code}.",
                " Mpe rider ukiwa umekiona kifurushi mbele yako.",
                Piece(" Hatupigi simu kuuliza msimbo.", 2),
                Piece(" Msaada {help}", 1),
            ],
        ),
        Kind.CODE_REPLACED: _t(
            [
                "{shop}: your new code for parcel {parcel} is {code}. The old one has stopped.",
                Piece(" Collect at {place} by {until}.", only_with="place"),
                Piece(" We never call to ask for it.", 2),
                Piece(" Help {help}", 1),
            ],
            [
                "{shop}: msimbo mpya wa kifurushi {parcel} ni {code}. Wa zamani haufanyi kazi.",
                Piece(" Chukua {place} hadi {until}.", only_with="place"),
                Piece(" Hatupigi simu kuuliza.", 2),
                Piece(" Msaada {help}", 1),
            ],
        ),
        Kind.PAY_SELLER: _t(
            [
                "{shop}: {amount} due for parcel {parcel} when you collect.",
                Piece(" Look inside first.", 2, only_without="sealed"),
                " Pay the seller's number shown there, not us.",
                Piece(_NO_LINKS[EN], 1),
            ],
            [
                "{shop}: {amount} italipwa kwa kifurushi {parcel} ukikichukua.",
                Piece(" Kagua ndani kwanza.", 2, only_without="sealed"),
                " Lipa nambari ya muuzaji hapo, si sisi.",
                Piece(_NO_LINKS[SW], 1),
            ],
        ),
        Kind.LAST_DAY: _t(
            [
                "{shop}: parcel {parcel} is still at {place}. Collect it by {until}.",
                Piece(" After that it goes back.", 3),
                Piece(" Use the code we sent you.", 1),
                Piece(" Need more time? Call {help}", 2),
            ],
            [
                "{shop}: kifurushi {parcel} bado kiko {place}. Kichukue kabla ya {until}.",
                Piece(" Baadaye kitarudishwa.", 3),
                Piece(" Tumia msimbo tuliokutumia.", 1),
                Piece(" Unahitaji muda? Piga {help}", 2),
            ],
        ),
        Kind.MORE_TIME: _t(
            [
                "{shop}: new last day to collect parcel {parcel} at {place}: {until}.",
                Piece(" It costs nothing for now.", 2),
                " If the shop sees another day, show this.",
                Piece(" You did not ask? Call {help}", 1),
            ],
            [
                "{shop}: siku mpya ya mwisho ya kifurushi {parcel} {place}: {until}.",
                Piece(" Ni bure kwa sasa.", 2),
                " Waonyeshe duka SMS hii.",
                Piece(" Hukuomba? Piga {help}", 1),
            ],
        ),
        Kind.LATE: _t(
            [
                Piece("{shop}: sorry, parcel {parcel} is late.", only_without="count"),
                Piece(
                    "{shop}: sorry, {count} parcels for you are late: {parcels}.", only_with="count"
                ),
                " We now expect {day}, but cannot promise it.",
                Piece(" You need to do nothing. We write when you can collect.", 1),
                _HELP_EN,
            ],
            [
                Piece("{shop}: samahani, kifurushi {parcel} kimechelewa.", only_without="count"),
                Piece(
                    "{shop}: samahani, vifurushi {count} vyako vimechelewa: {parcels}.",
                    only_with="count",
                ),
                " Tunatarajia {day}, lakini hatuwezi kuahidi.",
                Piece(" Huhitaji kufanya chochote. Tutakuandikia.", 1),
                _HELP_SW,
            ],
        ),
        Kind.GOING_BACK: _t(
            [
                "{shop}: parcel {parcel} is not waiting for you any more.",
                " It goes back to the seller.",
                Piece(" You owe us nothing.", 1),
                _HELP_EN,
            ],
            [
                "{shop}: kifurushi {parcel} hakikusubiri tena. Kinarudishwa kwa muuzaji.",
                Piece(" Hudaiwi chochote na sisi.", 1),
                _HELP_SW,
            ],
        ),
        Kind.FEE_RETURNED: _t(
            [
                "EasyLocker: we send back {amount} for parcel {parcel}, the same way it was paid.",
                Piece(" You need to do nothing.", 1),
                _HELP_EN,
            ],
            [
                "EasyLocker: tunarudisha {amount} za kifurushi {parcel}",
                " kwa njia ile ile ya malipo.",
                Piece(" Huhitaji kufanya chochote.", 1),
                _HELP_SW,
            ],
        ),
        Kind.CODE_LOCKED: _t(
            [
                "{shop}: the code for parcel {parcel} is locked after wrong tries.",
                " It is safe. You lose no time. We call you.",
                Piece(" We never ask for a code or PIN.", 1),
                _HELP_EN,
            ],
            [
                "{shop}: msimbo wa kifurushi {parcel} umefungwa kwa sababu ya makosa.",
                " Kiko salama na hupotezi muda. Tutakupigia.",
                Piece(" Hatuulizi msimbo wala PIN.", 1),
                _HELP_SW,
            ],
        ),
        Kind.PAYMENT_WAITS: _t(
            [
                "{shop}: the seller has not confirmed your payment for parcel {parcel} yet.",
                " Wait or go: it stays safe and you lose no time.",
                Piece(" Do not pay again.", 3),
                _HELP_EN,
            ],
            [
                "{shop}: muuzaji bado hajathibitisha malipo ya kifurushi {parcel}.",
                " Subiri au nenda: kiko salama na hupotezi muda.",
                Piece(" Usilipe tena.", 3),
                _HELP_SW,
            ],
        ),
        Kind.PAYMENT_WAIT_ENDED: _t(
            [
                "{shop}: we could not reach the seller about your payment for parcel {parcel}.",
                " Your days to collect go on now.",
                Piece(" Call us: {help}", 1),
            ],
            [
                "{shop}: hatukumpata muuzaji kuhusu malipo ya kifurushi {parcel}.",
                " Siku zako za kukichukua zinaendelea sasa.",
                Piece(" Tupigie: {help}", 1),
            ],
        ),
        Kind.PAYMENT_CAME: _t(
            [
                "{shop}: the seller has your payment for parcel {parcel}. You can collect it now",
                " with your code.",
                _HELP_EN,
            ],
            [
                "{shop}: muuzaji amepokea malipo ya kifurushi {parcel}. Kichukue sasa",
                " kwa msimbo wako.",
                _HELP_SW,
            ],
        ),
        Kind.PAYMENT_NOT_FOUND: _t(
            [
                "{shop}: the seller does not see your payment for parcel {parcel}.",
                " Send them your M-Pesa message.",
                Piece(" Do not pay again before that.", 3),
                _HELP_EN,
            ],
            [
                "{shop}: muuzaji haoni malipo yako ya kifurushi {parcel}.",
                " Mtumie ujumbe wako wa M-Pesa.",
                Piece(" Usilipe tena kabla ya hapo.", 3),
                _HELP_SW,
            ],
        ),
        Kind.PAYMENT_WAIVED: _t(
            [
                "{shop}: the seller lets you have parcel {parcel} without paying there.",
                " Collect it with your code.",
                _HELP_EN,
            ],
            [
                "{shop}: muuzaji amekubali uchukue kifurushi {parcel} bila kulipa hapo.",
                " Kichukue kwa msimbo wako.",
                _HELP_SW,
            ],
        ),
        Kind.MONEY_TO_COME_BACK: _t(
            [
                "{shop}: you did not get parcel {parcel}, and you said that you paid.",
                " The seller has to answer for that money. We follow it up.",
                _HELP_EN,
            ],
            [
                "{shop}: hukupata kifurushi {parcel}, na ulisema umelipa.",
                " Muuzaji anapaswa kujibu kuhusu pesa hizo. Tunafuatilia.",
                _HELP_SW,
            ],
        ),
        Kind.MONEY_SAID_REPAID: _t(
            [
                "{shop}: the seller says they paid you back for parcel {parcel}.",
                " Look in your own M-Pesa.",
                Piece(" Not there? Call {help}", 1),
            ],
            [
                "{shop}: muuzaji anasema amekurudishia pesa za kifurushi {parcel}.",
                " Angalia M-Pesa yako mwenyewe.",
                Piece(" Hazipo? Piga {help}", 1),
            ],
        ),
        Kind.SEALED: _t(
            [
                "{shop}: parcel {parcel} is booked for you",
                Piece(": {goods}", only_with="goods"),
                ".",
                " Sealed until you pay. You can refuse it unopened.",
                Piece(" Not what you ordered? Tell the seller now.", 1),
                Piece(" Help {help}", 2),
            ],
            [
                Piece("{shop}: kifurushi {parcel} chako kina {goods}.", only_with="goods"),
                Piece("{shop}: umewekewa kifurushi {parcel}.", only_without="goods"),
                " Kimefungwa hadi ulipe. Unaweza kukikataa bila kukifungua.",
                Piece(" Si ulichoagiza? Mwambie muuzaji sasa.", 1),
                Piece(" Msaada {help}", 2),
            ],
        ),
        Kind.REFUSED: _t(
            [
                "{shop}: we were told that you refused parcel {parcel}.",
                Piece(
                    " You did not? Call {help} by {call_by}, or it goes back.", only_with="call_by"
                ),
                Piece(" You did not? Call {help}. It stays until we know.", only_with="call"),
                Piece(
                    " It goes back. You did not refuse it? Call {help} now.", only_with="call_now"
                ),
                Piece(
                    " You did not? Say so on its page by {page_by}, or it goes back.",
                    only_with="page_by",
                ),
                Piece(
                    " You did not? Say so on its page. It stays until we know.", only_with="page"
                ),
                Piece(
                    " It goes back. You did not refuse it? Say so on its page now.",
                    only_with="page_now",
                ),
                Piece(" You owe us nothing.", 1),
            ],
            [
                "{shop}: tumeambiwa umekataa kifurushi {parcel}.",
                Piece(
                    " Hukukataa? Piga {help} kabla ya {call_by}, la sivyo kinarudi.",
                    only_with="call_by",
                ),
                Piece(" Hukukataa? Piga {help}. Kinabaki hadi tujue.", only_with="call"),
                Piece(" Kinarudi. Hukukataa? Piga {help} sasa.", only_with="call_now"),
                Piece(
                    " Hukukataa? Sema kwenye ukurasa wake kabla ya {page_by}, la sivyo kinarudi.",
                    only_with="page_by",
                ),
                Piece(
                    " Hukukataa? Sema kwenye ukurasa wake. Kinabaki hadi tujue.", only_with="page"
                ),
                Piece(" Kinarudi. Hukukataa? Sema kwenye ukurasa wake sasa.", only_with="page_now"),
                Piece(" Hudaiwi chochote na sisi.", 1),
            ],
            version=2,
        ),
        Kind.PUT_BACK: _t(
            [
                "{shop}: we were told that you gave parcel {parcel} back. We look into it.",
                Piece(" You did not, or you still have it? Call {help} now.", 1),
            ],
            [
                "{shop}: tumeambiwa umerudisha kifurushi {parcel}. Tunachunguza.",
                Piece(" Hukukirudisha, au bado unacho? Piga {help} sasa.", 1),
            ],
        ),
        Kind.PLACE_OUT: _t(
            [
                Piece(
                    "{shop}: {place} may not be able to give you parcel {parcel} now.",
                    only_without="ordered",
                ),
                Piece(
                    "{shop}: {place} may be unable to give you parcel {parcel}.",
                    only_with="ordered",
                ),
                " Ask before you go. Your days stand still until we write.",
                Piece(" Help {help}", 1),
            ],
            [
                "{shop}: huenda {place} haliwezi kukupa kifurushi {parcel} sasa.",
                " Uliza kwanza. Siku zako zimesimama hadi tukuandikie.",
                Piece(" Msaada {help}", 1),
            ],
        ),
        Kind.PLACE_BACK: _t(
            [
                "{shop}: you can collect parcel {parcel} at {place} again. Collect by {until}.",
                Piece(" Help {help}", 1),
            ],
            [
                "{shop}: unaweza kuchukua kifurushi {parcel} tena {place}. Kabla ya {until}.",
                Piece(" Msaada {help}", 1),
            ],
        ),
        Kind.PHONE_CHECK: _t(
            [
                "{shop}: type {code} on our page to {wish} parcel {parcel}.",
                Piece(" It works for {minutes} minutes.", 1),
                " It is not the code to collect. We never call to ask for it.",
                Piece(" You did not ask? Do nothing.", 2),
            ],
            [
                "{shop}: andika {code} kwenye ukurasa wetu ili {wish} kifurushi {parcel}.",
                Piece(" Inatumika dakika {minutes}.", 1),
                " Si msimbo wa kuchukua. Hatupigi simu kuiuliza.",
                Piece(" Hukuomba? Usifanye chochote.", 2),
            ],
        ),
        Kind.NOT_SENT: _t(
            [
                "{shop}: you refused parcel {parcel}. It is cancelled and will not be sent.",
                Piece(" You owe us nothing.", 1),
                _NOT_YOU_EN,
            ],
            [
                "{shop}: umekataa kifurushi {parcel}. Kimeghairiwa na hakitatumwa.",
                Piece(" Hudaiwi chochote na sisi.", 1),
                _NOT_YOU_SW,
            ],
        ),
        Kind.OTHER_COLLECTOR: _t(
            [
                "{shop}: you let somebody else collect parcel {parcel}.",
                Piece(" They need your code, so send it only to them.", 2),
                _NOT_YOU_EN,
            ],
            [
                "{shop}: umemruhusu mtu mwingine kuchukua kifurushi {parcel}.",
                Piece(" Atahitaji msimbo wako, mtumie yeye tu.", 2),
                _NOT_YOU_SW,
            ],
        ),
        Kind.TAKEN_BY_ANOTHER: _t(
            [
                "{shop}: ",
                Piece("{collector}", only_with="collector"),
                Piece("somebody with your code", only_without="collector"),
                " collected parcel {parcel}, {at}",
                Piece(", as you allowed.", only_with="collector"),
                Piece(", not the one you named.", only_with="another"),
                Piece(".", only_with="unnamed"),
                Piece(" Not right? Call {help}", 1),
            ],
            [
                "{shop}: ",
                Piece("{collector}", only_with="collector"),
                Piece("mtu mwenye msimbo wako", only_without="collector"),
                " amechukua kifurushi {parcel}, {at}",
                Piece(", kama ulivyoruhusu.", only_with="collector"),
                Piece(", siye uliyemtaja.", only_with="another"),
                Piece(".", only_with="unnamed"),
                Piece(" Si sawa? Piga {help}", 1),
            ],
        ),
        Kind.REPORT_TAKEN: _t(
            [
                "EasyLocker: we have your report {report} about parcel {parcel}.",
                Piece(" A person reads it by {until}.", 2),
                _NOT_YOU_EN,
            ],
            [
                "EasyLocker: tumepokea ripoti yako {report} kuhusu kifurushi {parcel}.",
                Piece(" Mtu ataisoma kabla ya {until}.", 2),
                _NOT_YOU_SW,
            ],
        ),
        Kind.REPORT_QUESTION: _t(
            [
                "EasyLocker: we have a question about your report {report}, parcel {parcel}.",
                " Open your parcel on our page to answer.",
                Piece(" We wait until {until}.", 1),
                _HELP_EN,
            ],
            [
                "EasyLocker: tuna swali kuhusu ripoti yako {report}, kifurushi {parcel}.",
                " Fungua kifurushi chako kwenye ukurasa wetu ujibu.",
                Piece(" Tunasubiri hadi {until}.", 1),
                _HELP_SW,
            ],
        ),
        Kind.REPORT_ANSWERED: _t(
            [
                "EasyLocker: we answered your report {report}, parcel {parcel}.",
                " Read it on our page.",
                Piece(" You do not agree? Say so there by {until}.", 1),
                _HELP_EN,
            ],
            [
                "EasyLocker: tumejibu ripoti yako {report}, kifurushi {parcel}.",
                " Soma jibu kwenye ukurasa wetu.",
                Piece(" Hukubali? Sema hapo kabla ya {until}.", 1),
                _HELP_SW,
            ],
        ),
        Kind.REPORTED_BY_BUYER: _t(
            [
                "EasyLocker: the buyer of parcel {parcel} tells us: {problem}.",
                " Look at the parcel on our page.",
                Piece(" Speak with the buyer if you can.", 1),
            ],
            [
                "EasyLocker: mnunuzi wa kifurushi {parcel} anatuambia: {problem}.",
                " Angalia kifurushi kwenye ukurasa wetu.",
                Piece(" Zungumza na mnunuzi ukiweza.", 1),
            ],
        ),
        Kind.DO_NOT_SEND: _t(
            [
                "EasyLocker: the buyer refused parcel {parcel} before it left you.",
                " It is cancelled, so do not send it.",
            ],
            [
                "EasyLocker: mnunuzi amekataa kifurushi {parcel} kabla hakijaondoka kwako.",
                " Kimeghairiwa, usikitume.",
            ],
        ),
        Kind.REFUSED_BY_BUYER: _t(
            [
                Piece(
                    "EasyLocker: the buyer did not take parcel {parcel}: {reason}.",
                    only_without="doubt",
                ),
                Piece(" It comes back to you, unless they object.", only_without="doubt"),
                Piece(
                    "EasyLocker: we were told that the buyer did not take parcel {parcel}.",
                    only_with="doubt",
                ),
                Piece(" We are not sure, so we ask them first.", only_with="doubt"),
                Piece(" We write when you need a code.", 1, only_without="doubt"),
            ],
            [
                Piece(
                    "EasyLocker: mnunuzi hakuchukua kifurushi {parcel}: {reason}.",
                    only_without="doubt",
                ),
                Piece(" Kinarudi kwako, asipopinga.", only_without="doubt"),
                Piece(
                    "EasyLocker: tumeambiwa mnunuzi hakuchukua kifurushi {parcel}.",
                    only_with="doubt",
                ),
                Piece(" Hatuna uhakika, tunamwuliza kwanza.", only_with="doubt"),
                Piece(" Tutakuandikia ukihitaji msimbo.", 1, only_without="doubt"),
            ],
            version=2,
        ),
        Kind.CODE_FOR_PICK_UP: _t(
            [
                "EasyLocker: code {code} for the pick-up of parcel {parcel}.",
                " Give it to the rider when you hand the parcel over, not before.",
            ],
            [
                "EasyLocker: msimbo {code} wa kuchukuliwa kwa kifurushi {parcel}.",
                " Mpe rider unapokabidhi kifurushi, si kabla.",
            ],
        ),
        Kind.CODE_FOR_RETURN: _t(
            [
                "EasyLocker: parcel {parcel} comes back to you. Code {code}.",
                " Give it only when the parcel is in your hands.",
            ],
            [
                "EasyLocker: kifurushi {parcel} kinarudi kwako. Msimbo {code}.",
                " Utoe tu ukiwa umekishika kifurushi.",
            ],
        ),
        Kind.CODE_FOR_HAND_ON: _t(
            [
                "EasyLocker: code {code} to take over parcels from a colleague: {number}.",
                " Count them first. Type or say the code only when you have all of them.",
            ],
            [
                "EasyLocker: msimbo {code} wa kupokea vifurushi kutoka kwa mwenzako: {number}.",
                " Vihesabu kwanza. Utoe msimbo tu ukiwa navyo vyote.",
            ],
        ),
        Kind.LATE_TO_BUYERS: _t(
            [
                Piece("EasyLocker: sorry, your parcel {parcel} is late.", only_without="count"),
                Piece(
                    "EasyLocker: sorry, {count} of your parcels are late: {parcels}.",
                    only_with="count",
                ),
                " We now expect {day}, but cannot promise it.",
                Piece(" We write to the buyers too.", 2),
                Piece(" Questions? {help}", 1),
            ],
            [
                Piece(
                    "EasyLocker: samahani, kifurushi {parcel} kimechelewa.", only_without="count"
                ),
                Piece(
                    "EasyLocker: samahani, vifurushi vyako {count} vimechelewa: {parcels}.",
                    only_with="count",
                ),
                " Tunatarajia {day}, lakini hatuwezi kuahidi.",
                Piece(" Tunawaandikia wanunuzi pia.", 2),
                Piece(" Maswali? {help}", 1),
            ],
        ),
        Kind.PAYMENT_ASKED: _t(
            [
                "EasyLocker: the buyer of parcel {parcel} says they paid {amount}",
                Piece(" to your number ending {till}", 3),
                ".",
                Piece(" They said so on {said_at}.", 2),
                " Look in your own M-Pesa, then answer in EasyLocker.",
            ],
            [
                "EasyLocker: mnunuzi wa kifurushi {parcel} anasema amelipa {amount}",
                Piece(" kwa nambari yako inayoishia {till}", 3),
                ".",
                Piece(" Alisema {said_at}.", 2),
                " Angalia M-Pesa yako, kisha ujibu kwenye EasyLocker.",
            ],
        ),
        Kind.PAYMENT_REMINDER: _t(
            [
                "EasyLocker: the buyer of parcel {parcel} is still waiting. They say they paid",
                " {amount}. Look in your own M-Pesa and answer in EasyLocker now.",
            ],
            [
                "EasyLocker: mnunuzi wa kifurushi {parcel} bado anasubiri. Anasema amelipa",
                " {amount}. Angalia M-Pesa yako na ujibu kwenye EasyLocker sasa.",
            ],
        ),
        Kind.MONEY_TO_PAY_BACK: _t(
            [
                "EasyLocker: parcel {parcel} did not reach its buyer,",
                " who says they paid you {amount}.",
                " Say in EasyLocker what happened to it.",
                Piece(" If you have it, pay it back.", 1),
            ],
            [
                "EasyLocker: kifurushi {parcel} hakikumfikia mnunuzi,",
                " anayesema alikulipa {amount}.",
                " Eleza kwenye EasyLocker.",
                Piece(" Kama unazo, mrudishie.", 1),
            ],
        ),
        Kind.PLACE_LOST: _t(
            [
                Piece(
                    "EasyLocker: no place is kept for parcel {parcel} any more. It is still"
                    " booked. Choose a place again in EasyLocker before you bring it.",
                    only_without="on_the_road",
                ),
                Piece(
                    "EasyLocker: parcel {parcel} is on its way, but {place} has no free place for"
                    " it now. It may have to wait.",
                    only_with="on_the_road",
                ),
                Piece(" Questions? {help}", 1),
            ],
            [
                Piece(
                    "EasyLocker: nafasi ya kifurushi {parcel} haijahifadhiwa tena. Oda bado ipo."
                    " Chagua mahali tena kwenye EasyLocker kabla ya kukileta.",
                    only_without="on_the_road",
                ),
                Piece(
                    "EasyLocker: kifurushi {parcel} kiko njiani, lakini {place} haina nafasi yake"
                    " kwa sasa. Huenda kikasubiri.",
                    only_with="on_the_road",
                ),
                Piece(" Maswali? {help}", 1),
            ],
        ),
        Kind.SIGN_IN_CODE: _t(
            [
                "{code} is your EasyLocker sign-in code. It works for {minutes} minutes.",
                " Tell it to nobody, not even us.",
            ],
            [
                "{code} ni msimbo wako wa kuingia EasyLocker. Unafanya kazi kwa dakika {minutes}.",
                " Usimwambie mtu yeyote, hata sisi.",
            ],
        ),
        Kind.PASSWORD_CHANGED: _t(
            ["EasyLocker: your email and password were changed.", _NOT_YOU_EN],
            ["EasyLocker: barua pepe na nenosiri lako vimebadilishwa.", _NOT_YOU_SW],
        ),
        Kind.EMAIL_NOT_ACCEPTED: _t(
            [
                "EasyLocker: your email and password were not changed, because this address cannot",
                " be used for your account. Try another one.",
                _NOT_YOU_EN,
            ],
            [
                "EasyLocker: barua pepe na nenosiri havikubadilishwa, kwa sababu anwani hii",
                " haiwezi kutumika. Jaribu nyingine.",
                _NOT_YOU_SW,
            ],
        ),
        Kind.PHONE_ON_HOLD: _t(
            [
                "EasyLocker: your work phone is on hold and checks no codes now.",
                " We call you within a day to hear you. Keep the parcels you have safe.",
                Piece(" Or call {help}", 1),
            ],
            [
                "EasyLocker: simu yako ya kazi imesimamishwa na haikagui misimbo sasa.",
                " Tutakupigia ndani ya siku moja. Tunza vifurushi ulivyo navyo.",
                Piece(" Au piga {help}", 1),
            ],
        ),
        Kind.TERMS_WILL_CHANGE: _t(
            [
                "EasyLocker: what your shop is paid, or how many parcels it takes, will change.",
                " See the new terms and their first day in EasyLocker.",
                Piece(" You do not agree? {help}", 1),
            ],
            [
                "EasyLocker: malipo ya duka lako au idadi ya vifurushi itabadilika.",
                " Tazama masharti mapya na siku ya kuanza kwenye EasyLocker.",
                Piece(" Hukubali? {help}", 1),
            ],
        ),
        Kind.EMERGENCY_ADMIN: _t(
            [
                "EasyLocker: somebody with access to the server made a system administrator",
                " without a second person. You know nothing of it? Call your colleagues now.",
            ],
            [
                "EasyLocker: mtu mwenye ufikiaji wa seva ameweka msimamizi wa mfumo",
                " bila mtu wa pili. Hujui kuhusu hili? Wapigie wenzako sasa.",
            ],
        ),
        Kind.MANY_PARCELS: _t(
            [
                "EasyLocker: a colleague looked at far more parcels than usual.",
                " Look at the notices on the staff page and ask them why.",
            ],
            [
                "EasyLocker: mwenzako ametazama vifurushi vingi kuliko kawaida.",
                " Tazama taarifa kwenye ukurasa wa wafanyakazi na umuulize sababu.",
            ],
        ),
        Kind.NEW_APPROVER: _t(
            [
                "EasyLocker: two colleagues made somebody administrator or operations.",
                " Not expected? See the notices on the staff page and ask them.",
            ],
            [
                "EasyLocker: wenzako wawili wamempa mtu jukumu la msimamizi au operesheni.",
                " Hukutarajia? Tazama taarifa za wafanyakazi na uwaulize.",
            ],
        ),
        Kind.MADE_ANSWERABLE: _t(
            [
                "EasyLocker wrote down that you or your shop have a parcel, after a record was",
                " lost. See which one in the app. You never had it? Say so there.",
                Piece(" Help {help}", 1),
            ],
            [
                "EasyLocker imeandika kuwa wewe au duka lako mna kifurushi, baada ya rekodi",
                " kupotea. Kitazame kwenye app. Hukuwahi kuwa nacho? Sema hapo.",
                Piece(" Msaada {help}", 1),
            ],
        ),
        Kind.WAY_IN_SEARCHED: _t(
            [
                "EasyLocker: somebody is trying very many parcel numbers on the pages for buyers.",
                " Buyers still get in. See where the tries come from and close those addresses.",
            ],
            [
                "EasyLocker: mtu anajaribu nambari nyingi za vifurushi kwenye kurasa za wanunuzi.",
                " Wanunuzi bado wanaingia. Angalia anakotoka na ufunge anwani hizo.",
            ],
        ),
        Kind.MANY_PHONE_CHECKS: _t(
            [
                "EasyLocker: buyers' pages asked for very many codes to prove a phone in an hour.",
                " No more are sent for now. See where they come from.",
            ],
            [
                "EasyLocker: kurasa za wanunuzi zimeomba misimbo mingi ya kuthibitisha simu.",
                " Haitumwi tena kwa sasa. Angalia inakotoka.",
            ],
        ),
        Kind.TILL_CHANGED: _t(
            [
                "EasyLocker: the number your buyers pay to was set or changed.",
                Piece(" If this was not you, call {help} now.", 1),
            ],
            [
                "EasyLocker: nambari ambayo wanunuzi wako hulipa imewekwa au imebadilishwa.",
                Piece(" Kama si wewe, piga {help} sasa.", 1),
            ],
        ),
    }
)


@dataclass(frozen=True)
class Rendered:
    text: str
    version: int
    given_whole: Sequence[UUID] = ()
    warned: Sequence[UUID] = ()
    """The parcels whose recipient reads here that we never send payment links."""

    @property
    def parts(self) -> int:
        return parts_of(self.text)


def render(
    kind: Kind,
    language: Language,
    fields: Mapping[str, Any],
    zone: ZoneInfo,
    numbers: Sequence[ParcelNumber] = (),
) -> Rendered:
    """`fields` may hold moments and days. Times are always those of the place. `ordered` stands
    behind the number of a parcel whose seller is not named."""
    said = {name: _said(value, language, zone) for name, value in fields.items()}
    pieces = TEMPLATES[kind].pieces[language]
    if any(number.is_new or not number.is_warned for number in numbers):
        pieces = _with_no_links(pieces, language)
    text, naming = "", None
    for naming in namings(numbers, whole_if_it_fits=kind in COLLECTION_CODES):
        parcel = " ".join(filter(None, (naming.parcel, said.get("ordered"))))
        text = _fitted(pieces, {**said, "parcel": parcel, "parcels": naming.parcels})
        if parts_of(text) == 1:
            break
    if naming is None:
        text = _fitted(pieces, said)
    warned = [number.parcel_id for number in numbers if _NO_LINKS[language] in text]
    whole = naming.given_whole if naming else ()
    return Rendered(text, TEMPLATES[kind].version, whole, warned)


def _with_no_links(pieces: Sequence[Piece], language: Language) -> Sequence[Piece]:
    """It leaves last, and stands before the number to call, which has no full stop."""
    no_links = _NO_LINKS[language]
    others = [piece for piece in pieces if piece.text != no_links]
    end = next((at for at, piece in enumerate(others) if "{help}" in piece.text), len(others))
    return [*others[:end], Piece(no_links, LAST), *others[end:]]


def _fitted(pieces: Sequence[Piece], said: Mapping[str, str | None]) -> str:
    kept = [piece for piece in pieces if _fits(piece, said)]
    while True:
        text = "".join(piece.text.format_map(_Fields(said)) for piece in kept)
        optional = [piece for piece in kept if piece.leave_out is not None]
        if parts_of(text) == 1 or not optional:
            return text
        kept.remove(min(optional, key=lambda piece: piece.leave_out or 0))


class _Fields(dict[str, str | None]):
    def __missing__(self, name: str) -> str:
        raise MissingField(name)


def _fits(piece: Piece, said: Mapping[str, str | None]) -> bool:
    if piece.only_with is not None and not said.get(piece.only_with):
        return False
    if piece.only_without is not None and said.get(piece.only_without):
        return False
    return piece.leave_out is None or all(said.get(name) for name in _names_in(piece.text))


def _names_in(text: str) -> list[str]:
    return [part.split("}")[0] for part in text.split("{")[1:]]


def _said(value: Any, language: Language, zone: ZoneInfo) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        local = value.astimezone(zone)
        return f"{_day(local.date(), language)} {local:%H:%M}"
    if isinstance(value, date):
        return _day(value, language)
    if isinstance(value, Mapping):
        return str(value[language.value])
    return str(value)


def _day(day: date, language: Language) -> str:
    return f"{DAYS[language][day.weekday()]} {day.day} {MONTHS[language][day.month - 1]}"
