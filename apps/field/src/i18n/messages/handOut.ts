import { m } from "../message";

/** A parcel that leaves a shop in the hands of its buyer, and what can go wrong before and after. */
export const handOut = {
  "out.fetch": m("Fetch it from the shelf", "Kichukue kwenye rafu"),
  "out.for": m("For {name}", "Cha {name}"),
  "out.hand": m(
    "Put it on the counter and keep your hand on it until the code is right.",
    "Kiweke kaunta na usikiachilie hadi msimbo uwe sahihi.",
  ),
  "out.hold": m("On hold: serve someone else", "Asubiri: hudumia mwingine"),
  "out.someoneElse": m("Someone else collects it", "Mtu mwingine anakichukua"),
  "out.adult": m(
    "Someone the buyer sent may collect. They need the last 4 digits and the code, as the buyer does.",
    "Aliyetumwa na mnunuzi anaweza kuchukua. Anahitaji tarakimu 4 za mwisho na msimbo, kama mnunuzi.",
  ),
  "out.named": m("{name} collects this", "{name} anachukua hiki"),
  "out.named.line": m(
    "Compare the name with the ID. Write nothing down, also not its number.",
    "Linganisha jina na kitambulisho. Usiandike chochote, hata nambari yake.",
  ),
  "out.named.other": m(
    "The names can be in another order, or one can be a married name. No ID, or somebody else? The digits and the code decide.",
    "Majina yanaweza kuwa kwa mpangilio mwingine, au moja ni la ndoa. Hana kitambulisho, au ni mtu mwingine? Tarakimu na msimbo ndivyo vinaamua.",
  ),
  "out.named.fetch": m("The buyer lets {name} collect it", "Mnunuzi amemruhusu {name} akichukue"),
  "out.named.fetch.line": m(
    "The buyer can still come themselves.",
    "Mnunuzi bado anaweza kuja mwenyewe.",
  ),
  "out.named.old": m(
    "There is no network, so the buyer may have changed this since {time}.",
    "Hakuna mtandao, kwa hivyo huenda mnunuzi amebadilisha hili tangu {time}.",
  ),
  "out.nobodyNamed": m("The buyer named nobody", "Mnunuzi hakumtaja mtu"),
  "out.nobodyNamed.line": m(
    "That is fine. The digits and the code decide.",
    "Ni sawa. Tarakimu na msimbo ndivyo vinaamua.",
  ),
  "out.namedUnknown": m(
    "This phone cannot see if the buyer named someone",
    "Simu hii haioni kama mnunuzi alimtaja mtu",
  ),
  "out.namedUnknown.line": m(
    "If they say so, support can look it up. Without the code the parcel stays here.",
    "Wakisema hivyo, huduma inaweza kuangalia. Bila msimbo kifurushi kinabaki hapa.",
  ),
  "out.askId": m(
    "Ask to see an ID. Look at it, give it back and write nothing down. Without one the code is still enough.",
    "Omba kuona kitambulisho. Kiangalie, kirudishe na usiandike chochote. Bila hicho msimbo bado unatosha.",
  ),
  "out.isNamed.id": m("{name}, and I saw the ID", "{name}, na nimeona kitambulisho"),
  "out.isNamed.noId": m("{name}, without an ID", "{name}, bila kitambulisho"),
  "out.another.id": m("Someone else, and I saw an ID", "Mtu mwingine, na nimeona kitambulisho"),
  "out.another.noId": m("Someone else, without an ID", "Mtu mwingine, bila kitambulisho"),
  "out.noCode": m("They have no code", "Hawana msimbo"),
  "out.noCode.say": m(
    "I can only give it with the code. Please call the person on the parcel. They can read it to you.",
    "Ninaweza kukitoa kwa msimbo tu. Tafadhali mpigie mtu aliye kwenye kifurushi. Anaweza kukusomea.",
  ),
  "out.shelfLeft.one": m("{n} parcel is still on {shelf}", "Kifurushi {n} bado kiko {shelf}"),
  "out.shelfLeft.other": m("{n} parcels are still on {shelf}", "Vifurushi {n} bado viko {shelf}"),
  "after.wrong": m("They say something is wrong", "Wanasema kuna tatizo"),
  "after.what": m("What do they say?", "Wanasema nini?"),
  "after.NOT_ORDERED": m("It is not what I ordered", "Si nilichoagiza"),
  "after.EMPTY": m("It is empty, or something is missing", "Ni tupu, au kuna kinachokosekana"),
  "after.DAMAGED": m("It is damaged", "Kimeharibika"),
  "after.say": m(
    "I am sorry. You can give it back to me, exactly as it is, and our support looks at it with you.",
    "Pole sana. Unaweza kunirudishia, kilivyo, na huduma yetu itakiangalia pamoja nawe.",
  ),
  "after.cannot": m(
    "This app cannot take it back on record at a door yet",
    "Programu hii bado haiwezi kurekodi kukirudisha mlangoni",
  ),
  "after.cannot.line": m(
    "Leave it with them and call support together. Without a record you would carry it with no proof.",
    "Kiache kwao na mpigie huduma pamoja. Bila rekodi utakibeba bila ushahidi.",
  ),
  "after.takeBack": m("They give it back to me", "Wananirudishia"),
  "after.theyKeep": m("They keep it", "Wanabaki nacho"),
  "after.scan": m("Scan it back in", "Kiskani tena"),
  "after.asItIs": m(
    "Close it as it is. Do not repair or tidy it.",
    "Kifunge kilivyo. Usikitengeneze wala kukipanga.",
  ),
  "after.back": m("You have it again", "Unacho tena"),
  "after.back.line": m(
    "Do not deliver it again. Hand it in at the hub today, apart from the others.",
    "Usikipeleke tena. Kikabidhi kituoni leo, kando na vingine.",
  ),
  "after.call": m("Call support now, while they are here", "Piga simu ya huduma sasa, wakiwa hapa"),
  "after.call.line": m(
    "This app cannot open a case yet. Support can, and gives the customer a number.",
    "Programu hii haiwezi kufungua kesi bado. Huduma inaweza, na inampa mteja namba.",
  ),
  "after.case": m("A case is open", "Kesi imefunguliwa"),
  "after.case.say": m(
    "This is your case number. Please take a photo of it.",
    "Hii ni namba ya kesi yako. Tafadhali ipige picha.",
  ),
  "after.kept.say": m(
    "Please keep everything, also the bag and the label. Support calls you.",
    "Tafadhali hifadhi kila kitu, hata mfuko na lebo. Huduma itakupigia.",
  ),
  "after.late": m("This phone cannot take it back now", "Simu hii haiwezi kukirudisha sasa"),
  "after.late.line": m(
    "It was handed over more than {n} minutes ago. The customer calls support, and keeps everything.",
    "Kilikabidhiwa zaidi ya dakika {n} zilizopita. Mteja apige simu ya huduma, na ahifadhi kila kitu.",
  ),
  "notWanted.title": m("They do not want it", "Hawakitaki"),
  "notWanted.saved": m("It goes back to the seller", "Kinarudi kwa muuzaji"),
  "notWanted.saved.line": m(
    "It stays in the shop until a rider comes for it. Put it on the shelf “Leaves”.",
    "Kinabaki dukani hadi mwendeshaji akijie. Kiweke kwenye rafu “Vinavyotoka”.",
  ),
  "notWanted.say": m(
    "That is fine. It goes back to the seller. You pay nothing here.",
    "Ni sawa. Kinarudi kwa muuzaji. Hulipi chochote hapa.",
  ),
  "notWanted.only": m(
    "Only the person on the parcel can say this. Someone who was sent only leaves without it.",
    "Mtu aliye kwenye kifurushi pekee anaweza kusema hivi. Aliyetumwa anaondoka tu bila hicho.",
  ),
  "holds.title": m("On hold", "Wanaosubiri"),
  "holds.none": m("Nobody is on hold", "Hakuna anayesubiri"),
  "holds.none.line": m(
    "When a customer looks for an SMS, put them on hold and serve the next one.",
    "Mteja akitafuta SMS, mwache asubiri na umhudumie anayefuata.",
  ),
  "holds.tap": m("Tap one to go on", "Gusa mmoja kuendelea"),
  "holds.end": m("They left. Put it back on the shelf", "Wameondoka. Kirudishe kwenye rafu"),
  "holds.NO_CODE": m("Looks for the code", "Anatafuta msimbo"),
  "holds.SELLER": m("Waits for the seller’s answer", "Anasubiri jibu la muuzaji"),
  "holds.SUPPORT": m("Waits for support", "Anasubiri huduma"),
  "holds.OTHER": m("Waits", "Anasubiri"),
  "holds.for": m("{why}. {time}", "{why}. {time}"),
  "holds.serve": m("Serve someone new", "Hudumia mwingine"),
  "back.title": m("Give back to the seller", "Mrudishie muuzaji"),
  "back.fetch": m("Fetch it, then scan it", "Kichukue, kisha ukiskani"),
} as const;
