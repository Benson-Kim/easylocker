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
        "menu.where": ("Where is my parcel?", "Kifurushi kiko wapi?"),
        "menu.code": ("Send my code again", "Nitumie msimbo tena"),
        "menu.time": ("More time to collect", "Muda zaidi wa kuchukua"),
        "menu.refuse": ("I do not want it", "Sikitaki"),
        "menu.is_it_ours": ("Is this SMS real?", "Je, SMS hii ni ya kweli?"),
        "menu.paid": ("A buyer says they paid", "Mnunuzi anasema amelipa"),
        "menu.language": ("Kiswahili", "English"),
        "help": ("Help {phone}", "Msaada {phone}"),
        "back": ("0 Back", "0 Rudi"),
        "mine.which": ("Which parcel?", "Kifurushi kipi?"),
        "mine.more": ("Others: call us", "Vingine: tupigie"),
        "mine.a_seller": ("a seller", "muuzaji"),
        "parcel": ("Parcel {number}, {seller}", "Kifurushi {number}, {seller}"),
        "where.none": (
            "No parcel is on its way to this phone.",
            "Hakuna kifurushi kinachokuja kwa simu hii.",
        ),
        "where.parcel": ("Parcel {number}", "Kifurushi {number}"),
        "where.at": ("At {place}", "Kipo {place}"),
        "where.a_shop": ("a shop, call us", "dukani, tupigie"),
        "where.today": ("Open today {hours}", "Leo {hours}"),
        "where.closed_until": ("Closed until {day}", "Limefungwa hadi {day}"),
        "where.closed": ("Closed now. Call us", "Limefungwa. Tupigie"),
        "where.out_of_use": ("It gives nothing out now", "Halitoi vifurushi sasa"),
        "where.last_day": ("Last day {day}", "Mwisho {day}"),
        "where.time_stands_still": (
            "Your time stands still, you lose no day",
            "Muda umesimama, hupotezi siku",
        ),
        "where.to_pay": ("Pay the seller first", "Mlipe muuzaji kwanza"),
        "where.said_paid": (
            "Seller must confirm your payment",
            "Muuzaji hajathibitisha malipo",
        ),
        "where.locked": ("The code is locked. Call us", "Msimbo umefungwa. Tupigie"),
        "where.not_confirmed": (
            "The shop has not confirmed it yet",
            "Duka bado halijathibitisha",
        ),
        "where.silent": ("No news from there since {day}", "Hakuna habari tangu {day}"),
        "where.unsent": (
            "The seller still has it. You get an SMS when it is on its way.",
            "Muuzaji bado anacho. Utapata SMS kikitumwa.",
        ),
        "where.on_the_way": ("It is on its way.", "Kiko njiani."),
        "where.with_rider": ("A rider is bringing it.", "Msafirishaji anakileta."),
        "where.expected": ("Expect it on {day}.", "Kitarajie {day}."),
        "where.late": (
            "It is late. We expected it on {day}.",
            "Kimechelewa. Tulikitarajia {day}.",
        ),
        "where.missed": (
            "We came on {day} and could not hand it over.",
            "Tulikuja {day} lakini hatukuweza kukikabidhi.",
        ),
        "where.last_news": ("Last news {day}", "Habari za mwisho {day}"),
        "where.goes_back": ("It goes back to the seller.", "Kinarudi kwa muuzaji."),
        "where.returned": ("The seller has it back.", "Muuzaji amekipokea tena."),
        "where.held": (
            "We keep it until a problem with it is solved. Call us to hear more.",
            "Tunakiweka hadi tatizo lake litatuliwe. Tupigie ujue zaidi.",
        ),
        "where.lost": (
            "It is lost and will not come. We are sorry. Call us.",
            "Kimepotea na hakitakuja. Samahani. Tupigie.",
        ),
        "where.damaged": (
            "It was damaged and will not come. We are sorry. Call us.",
            "Kimeharibika na hakitakuja. Samahani. Tupigie.",
        ),
        "where.gone": ("It will not come any more. Call us.", "Hakitakuja tena. Tupigie."),
        "where.not_sent": (
            "You refused it, so it was not sent.",
            "Ulikikataa, kwa hivyo hakikutumwa.",
        ),
        "where.cancelled": (
            "The seller cancelled it. It will not be sent.",
            "Muuzaji amekighairi. Hakitatumwa.",
        ),
        "where.handed_over": (
            "Handed over on {day}. Not to you? Call us.",
            "Kilikabidhiwa {day}. Si kwako? Tupigie.",
        ),
        "code.none": (
            "No parcel for this phone needs a code now.",
            "Hakuna kifurushi cha simu hii kinachohitaji msimbo sasa.",
        ),
        "code.sent": (
            "The code for parcel {number} goes to this phone by SMS. It can take 2 minutes. Give it"
            " only where you collect.",
            "Msimbo wa kifurushi {number} unatumwa kwa SMS kwa simu hii. Huchukua hadi dakika 2."
            " Utoe unapochukua tu.",
        ),
        "code.waits": (
            "No SMS leaves now. We send the code for parcel {number} as soon as we can. Urgent?"
            " Call us.",
            "SMS hazitoki sasa. Tutatuma msimbo wa kifurushi {number} mara tutakapoweza. Haraka?"
            " Tupigie.",
        ),
        "refused.not_there_yet": (
            "The code comes by SMS when the parcel is there.",
            "Msimbo utakuja kwa SMS kifurushi kikifika.",
        ),
        "refused.no_code_needed": (
            "The code comes by SMS when the parcel is there.",
            "Msimbo utakuja kwa SMS kifurushi kikifika.",
        ),
        "refused.code_locked": (
            "This code is locked after wrong tries. Call us, we check who you are first.",
            "Msimbo umefungwa baada ya makosa. Tupigie, tutahakikisha wewe ni nani kwanza.",
        ),
        "refused.asked_too_often": (
            "We sent this code as often as we can for now. Look for our last SMS, or call us.",
            "Tumetuma msimbo huu mara zote zinazowezekana sasa. Tafuta SMS yetu, au tupigie.",
        ),
        "refuse.elsewhere": (
            "You cannot refuse a parcel in this menu yet. Say it to the rider or at the shop, or"
            " call us.",
            "Bado huwezi kukataa kifurushi hapa. Mwambie anayekileta au duka, au tupigie.",
        ),
        "refuse.none": (
            "No parcel for this phone can be refused now.",
            "Hakuna kifurushi cha simu hii unachoweza kukataa sasa.",
        ),
        "refuse.goes_back": ("It goes back to the seller.", "Kitarudi kwa muuzaji."),
        "refuse.not_sent": ("The seller will not send it.", "Muuzaji hatakituma."),
        "refuse.for_good": ("This cannot be undone.", "Huwezi kubadilisha baadaye."),
        "refuse.NOT_ORDERED": ("I did not order it", "Sikukiagiza"),
        "refuse.CHANGED_MIND": ("I changed my mind", "Nimebadilisha nia"),
        "refuse.money": (
            "Paid? Ask the seller for your money",
            "Umelipa? Mdai muuzaji pesa zako",
        ),
        "refuse.at_the_door": (
            "It is on its way. Tell the rider who brings it that you do not want it.",
            "Kiko njiani. Mwambie anayekileta kuwa hukitaki.",
        ),
        "refuse.at_the_shop": (
            "It is on its way. When it is at the shop you can refuse it here or there.",
            "Kiko njiani. Kikifika dukani unaweza kukikataa hapa au pale.",
        ),
        "refuse.goes_back.done": (
            "Done. Parcel {number} goes back to the seller.",
            "Tayari. Kifurushi {number} kinarudi kwa muuzaji.",
        ),
        "refuse.not_sent.done": (
            "Done. Parcel {number} is cancelled and will not be sent.",
            "Tayari. Kifurushi {number} kimeghairiwa na hakitatumwa.",
        ),
        "refuse.sms": (
            "You owe us nothing. An SMS confirms it.",
            "Hatukudai chochote. SMS itathibitisha.",
        ),
        "time.none": (
            "No parcel waits for this phone at a shop or in a locker now.",
            "Hakuna kifurushi kinachosubiri simu hii dukani au kwenye kabati sasa.",
        ),
        "time.now": ("Last day now: {day}", "Siku ya mwisho sasa: {day}"),
        "time.new": ("New last day: {day}", "Siku mpya: {day}"),
        "time.free": ("It costs nothing for now", "Ni bure kwa sasa"),
        "time.yes": ("1 Yes, more time", "1 Ndiyo, niongezee"),
        "time.given": (
            "Done. Collect parcel {number} by {day}. You get it by SMS too.",
            "Tayari. Chukua kifurushi {number} kabla ya {day}. Utapata SMS pia.",
        ),
        "refused.goes_back": (
            "The time to collect it is over and it goes back to the seller.",
            "Muda wa kukichukua umeisha na kinarudi kwa muuzaji.",
        ),
        "refused.refused": (
            "We were told that you do not want this parcel.",
            "Tuliambiwa hutaki kifurushi hiki.",
        ),
        "refused.in_doubt": (
            "We are finding out where this parcel is. Do not go to the shop yet.",
            "Tunatafuta kifurushi hiki kilipo. Usiende dukani bado.",
        ),
        "refused.time_stands_still": (
            "Your time stands still now, so you lose no day. Try again when it runs.",
            "Muda wako umesimama sasa, hupotezi siku. Jaribu tena ukiendelea.",
        ),
        "refused.place_is_closing": (
            "The shop cannot keep it any longer. Collect it by the last day.",
            "Duka haliwezi kukiweka zaidi. Kichukue kabla ya siku ya mwisho.",
        ),
        "refused.no_more_time": (
            "You had more time as often as we can give it. Collect it by the last day.",
            "Umeongezewa muda mara zote zinazowezekana. Kichukue kabla ya siku ya mwisho.",
        ),
        "refused.place_is_full": (
            "The shop is full and needs the room. Collect it by the last day.",
            "Duka limejaa na linahitaji nafasi. Kichukue kabla ya siku ya mwisho.",
        ),
        "refused.not_waiting": (
            "This parcel does not wait at a shop now.",
            "Kifurushi hiki hakisubiri dukani sasa.",
        ),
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
        "paid.elsewhere": (
            "You cannot answer in this menu yet. Look in your own M-Pesa, then answer in"
            " EasyLocker on the web, under Pay on delivery.",
            "Bado huwezi kujibu hapa. Tazama M-Pesa yako, kisha ujibu kwenye EasyLocker mtandaoni:"
            " Kulipa wakati wa kupokea.",
        ),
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
