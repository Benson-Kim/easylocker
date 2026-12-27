import { type Message, m } from "./message";
import type { MessageKey } from "./messages";

/** Said instead of the rider's words on a shop's phone. The values in them stay the same. */
export const shopWords: Partial<Readonly<Record<MessageKey, Message>>> = {
  nextJob: m("Next customer", "Mteja anayefuata"),
  "keep.goOn": m("On hold: serve someone else", "Asubiri: hudumia mwingine"),
  "keep.leaveWithSeller": m("Give it back to the seller", "Mrudishie muuzaji"),
  "keep.locked.line": m(
    "Too many tries. The parcel stays in the shop.",
    "Majaribio yamezidi. Kifurushi kinabaki dukani.",
  ),
  "keep.locked.wait": m(
    "They may wait or come back. Both are fine.",
    "Wanaweza kusubiri au kurudi. Zote ni sawa.",
  ),
  "keep.expired.line": m(
    "They need a new one. The parcel stays in the shop until then.",
    "Wanahitaji mpya. Kifurushi kinabaki dukani hadi hapo.",
  ),
  "keep.used.line": m(
    "The parcel stays in the shop. Two parcels may have been mixed up.",
    "Kifurushi kinabaki dukani. Huenda vifurushi viwili vimechanganywa.",
  ),
  "keep.noCheck.say": m(
    "Your code may be fine. Our phone cannot check it now. Your parcel is safe here. Please give me a few minutes.",
    "Msimbo wako unaweza kuwa sawa. Simu yetu haiwezi kuuhakiki sasa. Kifurushi chako kiko salama hapa. Tafadhali nipe dakika chache.",
  ),
  "keep.stayHere": m("Try this", "Jaribu hivi"),
  "keep.stayHere.line": m(
    "Take the phone to where it has network, or use the shop’s other phone if it took the parcel in. The parcel stays inside.",
    "Peleka simu palipo na mtandao, au tumia simu nyingine ya duka kama ndiyo ilikipokea. Kifurushi kibaki ndani.",
  ),
  "keep.notSaved.yours": m(
    "On record the parcel is still with the shop.",
    "Kwenye rekodi kifurushi bado kiko dukani.",
  ),
  "keep.notActive.line": m(
    "It is paused or waits for approval. The parcel stays in the shop. Call support.",
    "Imesimamishwa au inasubiri idhini. Kifurushi kinabaki dukani. Piga simu ya huduma.",
  ),
  "keep.fee.say": m(
    "There is a fee to pay first. Please call the number on your SMS.",
    "Kuna ada ya kulipa kwanza. Tafadhali piga namba iliyo kwenye SMS yako.",
  ),
  "give.stillHere": m("It is still here", "Bado kiko hapa"),
  "break.look": m(
    "Look on the counter and the shelf for the one ending {ending}.",
    "Tafuta kaunta na kwenye rafu kinachoishia {ending}.",
  ),
  "break.no": m("No, it is still here", "Hapana, bado kiko hapa"),
  "still.title": m("It is still here", "Bado kiko hapa"),
  "given.held": m("The shop had it", "Duka lilikuwa nacho"),
  "given.done": m(
    "On record this parcel is no longer with the shop.",
    "Kwenye rekodi kifurushi hiki hakiko tena dukani.",
  ),
  "given.proof": m(
    "Do not clear the app before it is sent. This record is the shop’s proof.",
    "Usifute programu kabla haijatumwa. Rekodi hii ni ushahidi wa duka.",
  ),
  "else.sent.line": m("Fine, also a child. They type it", "Sawa, hata mtoto. Aandike mwenyewe"),
  "else.keep": m("The parcel stays here", "Kifurushi kinabaki hapa"),
  "noCode.noNetwork": m(
    "The code cannot be sent from here. The parcel stays in the shop, or call support.",
    "Msimbo hauwezi kutumwa kutoka hapa. Kifurushi kinabaki dukani, au piga simu ya huduma.",
  ),
  "noCode.never.line": m(
    "A new number is a job for support, not for the counter.",
    "Namba mpya ni kazi ya huduma, si ya kaunta.",
  ),
  "right.keep": m(
    "{name} may look at the outside. Keep your hand on it until the code is right.",
    "{name} anaweza kuangalia nje. Usiachilie hadi msimbo uwe sahihi.",
  ),
  "wrong.putBack": m(
    "Nothing is recorded. Put {ending} back on its shelf.",
    "Hakuna kilichorekodiwa. Rudisha {ending} kwenye rafu yake.",
  ),
  "wrong.notInBag": m("The right one is not on its shelf", "Kinachotakiwa hakiko kwenye rafu"),
  "willNot.stays": m("The parcel stays in the shop.", "Kifurushi kinabaki dukani."),
  "today.refused.line": m(
    "The one ending {ending}. On record it is still with the shop.",
    "Kinachoishia {ending}. Kwenye rekodi bado kiko dukani.",
  ),
  "help.youFirst": m("People first. Parcels later.", "Watu kwanza. Vifurushi baadaye."),
  "help.parcels": m("What is in the shop, to read out", "Vilivyo dukani, vya kusoma kwa simu"),
  "help.ROBBED": m("We were robbed, or I do not feel safe", "Tumeibiwa, au sijisikii salama"),
  "help.ROBBED.1": m(
    "Do not fight and do not follow. Give them what they ask for.",
    "Usipigane wala usiwafuate. Wape wanachotaka.",
  ),
  "help.POLICE": m("Police are here", "Polisi wako hapa"),
  "help.POLICE.first": m("Stay calm. Show the shop’s papers.", "Tulia. Onyesha hati za duka."),
  "help.POLICE.1": m(
    "Say that you keep parcels for other people.",
    "Sema kwamba unatunza vifurushi vya watu wengine.",
  ),
  "help.ILL": m("Someone is ill or hurt", "Mtu ni mgonjwa au ameumia"),
  "help.ILL.first": m("Help them first.", "Msaidie kwanza."),
  "help.ILL.1": m("Do not leave them alone.", "Usimwache peke yake."),
  "help.ILL.3": m(
    "Close the shop if you must. The parcels can wait.",
    "Funga duka ikibidi. Vifurushi vinaweza kusubiri.",
  ),
  "what.title": m("What we record at this shop", "Tunachorekodi katika duka hili"),
  "what.where": m("Never where you are", "Kamwe si mahali ulipo"),
  "what.where.line": m(
    "This phone does not look for its place. It belongs to the shop, and the shop does not move.",
    "Simu hii haitafuti mahali ilipo. Ni ya duka, na duka halisogei.",
  ),
  "what.where.seen": m("Seen by: nobody", "Huonwa na: hakuna"),
  "what.times": m("Who was on duty", "Nani alikuwa zamu"),
  "what.times.line": m(
    "The name you choose stands beside each record you make. For now it stays on this phone.",
    "Jina unalochagua liko kando ya kila rekodi unayoandika. Kwa sasa linabaki kwenye simu hii.",
  ),
  "what.times.seen": m(
    "Seen by: everyone who uses this phone",
    "Huonwa na: kila anayetumia simu hii",
  ),
  "what.calls": m("What you noted for later", "Ulichoandika kwa baadaye"),
  "what.calls.line": m(
    "Shelves, customers on hold, and parcels you could not find. Never what a customer typed.",
    "Rafu, wateja wanaosubiri, na vifurushi ambavyo hukuvipata. Kamwe si alichoandika mteja.",
  ),
  "what.calls.seen": m(
    "Seen by: everyone who uses this phone",
    "Huonwa na: kila anayetumia simu hii",
  ),
  "what.parcels": m("Each parcel that comes and goes", "Kila kifurushi kinachokuja na kutoka"),
  "what.parcels.line": m(
    "It shows when the shop took a parcel in, and when it left.",
    "Inaonyesha duka lilipopokea kifurushi, na kilipotoka.",
  ),
  "what.parcels.seen": m(
    "Seen by: support, whoever runs the shop, the other side",
    "Huonwa na: huduma, anayesimamia duka, upande mwingine",
  ),
  "rights.not.1": m("We do not measure how fast you serve", "Hatupimi kasi ya huduma yako"),
  "rights.not.2": m("We do not listen or film", "Hatusikilizi wala kurekodi video"),
  "rights.auto.line": m(
    "When a permit has run out, new parcels stop. You can ask a person to look again.",
    "Kibali kikiisha muda, vifurushi vipya vinasimama. Unaweza kuomba mtu aangalie tena.",
  ),
  "signOut.do": m("Take my name off this phone", "Ondoa jina langu kwenye simu hii"),
  "more.record": m("What this phone recorded", "Ilichorekodi simu hii"),
  "record.title": m("What this phone recorded", "Ilichorekodi simu hii"),
  "today.paused.line": m(
    "It cannot check codes now. Ask support for the reason. The parcels stay in the shop.",
    "Haiwezi kuhakiki misimbo sasa. Iulize huduma sababu. Vifurushi vinabaki dukani.",
  ),
  "pay.keep": m("The parcel stays here", "Kifurushi kinabaki hapa"),
  "pay.goKeep": m("Put it back on the shelf", "Kirudishe kwenye rafu"),
  "pay.mustGo": m("On hold: serve someone else", "Asubiri: hudumia mwingine"),
  "pay.long": m("They may go home, or wait", "Wanaweza kwenda nyumbani, au kusubiri"),
  "pay.noAnswerHere": m(
    "The seller’s answer cannot reach this phone",
    "Jibu la muuzaji haliwezi kufika kwenye simu hii",
  ),
  "pay.left": m("The parcel stays in the shop", "Kifurushi kinabaki dukani"),
  "willNot.noMoney.line": m("It stays here. They can come back", "Kinabaki hapa. Wanaweza kurudi"),
  "after.say": m(
    "I am sorry. You can leave it here, exactly as it is, and our support looks at it with you.",
    "Pole sana. Unaweza kukiacha hapa, kilivyo, na huduma yetu itakiangalia pamoja nawe.",
  ),
  "after.takeBack": m("They leave it here", "Wanakiacha hapa"),
  "after.back": m("It is back in the shop", "Kimerudi dukani"),
  "after.back.line": m(
    "Put it on the shelf “Kept apart”. Nobody may have it or open it until support has decided.",
    "Kiweke kwenye rafu “Kando”. Mtu yeyote asikichukue wala kukifungua hadi huduma iamue.",
  ),
};
