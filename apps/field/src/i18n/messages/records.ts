import { m } from "../message";

export const records = {
  "records.title": m("Records on this phone", "Rekodi kwenye simu hii"),
  "records.waiting": m("waiting to send", "zinasubiri kutumwa"),
  "records.last": m("Last sync {time}", "Ilisawazishwa mara ya mwisho {time}"),
  "records.order": m("In this order", "Kwa mpangilio huu"),
  "records.byThemselves": m(
    "They send by themselves when there is network. You do not have to wait here.",
    "Hujituma zenyewe penye mtandao. Huhitaji kusubiri hapa.",
  ),
  "records.send": m("Send now", "Tuma sasa"),
  "records.sending": m(
    "You can go on working. Do not turn off the phone.",
    "Unaweza kuendelea na kazi. Usizime simu.",
  ),
  "records.all": m("All sent", "Zote zimetumwa"),
  "records.left.one": m(
    "{n} record from before this phone was paired again",
    "Rekodi {n} ya kabla ya kuunganisha simu hii tena",
  ),
  "records.left.other": m(
    "{n} records from before this phone was paired again",
    "Rekodi {n} za kabla ya kuunganisha simu hii tena",
  ),
  "records.left.waits": m(
    "They are safe here and go to our office after it has said yes to this phone. Do not delete the app.",
    "Ziko salama hapa na zitatumwa ofisini kwetu baada ya kuikubali simu hii. Usifute programu.",
  ),
  "records.left.notYet": m(
    "Our system cannot take them yet. They stay safe here. Do not delete the app, and tell support about them.",
    "Mfumo wetu bado hauwezi kuzipokea. Zinabaki salama hapa. Usifute programu, na uwaambie huduma kuzihusu.",
  ),
  "records.left.refused": m(
    "Our system did not take them. They stay safe here. Support has to look at them.",
    "Mfumo wetu haukuzipokea. Zinabaki salama hapa. Huduma lazima izitazame.",
  ),
  "records.mine": m("See my record", "Ona rekodi yangu"),
  "records.old.one": m("{n} record waits for {age}", "Rekodi {n} inasubiri kwa {age}"),
  "records.old.other": m(
    "{n} records wait, the oldest for {age}",
    "Rekodi {n} zinasubiri, ya zamani kwa {age}",
  ),
  "records.old.line": m(
    "They are safe here. But if this phone is lost or broken, they are gone.",
    "Ziko salama hapa. Lakini simu hii ikipotea au kuharibika, zitapotea.",
  ),
  "records.try": m("Try this", "Jaribu hivi"),
  "records.try.1": m("Turn mobile data off and on.", "Zima na uwashe data ya simu."),
  "records.try.2": m(
    "Go to a place where you had network before.",
    "Nenda mahali ulipokuwa na mtandao awali.",
  ),
  "records.try.3": m("Use Wi-Fi in a shop.", "Tumia Wi-Fi dukani."),
  "records.noAnswer": m("Our system did not answer", "Mfumo wetu haukujibu"),
  "records.refused": m("Our system did not take them", "Mfumo wetu haukuzipokea"),
  "records.refused.line": m(
    "They stay on this phone. Call support. Do not sign out or delete the app.",
    "Zinabaki kwenye simu hii. Piga simu ya huduma. Usitoke wala kufuta programu.",
  ),
  "records.storage": m(
    "The phone could not read or keep something. Restart it, then try again.",
    "Simu haikuweza kusoma au kuhifadhi kitu. Iwashe upya, kisha jaribu tena.",
  ),
  "clock.title": m("The clock is wrong", "Saa si sahihi"),
  "clock.ahead": m("This phone is ahead by {by}", "Simu hii iko mbele kwa {by}"),
  "clock.behind": m("This phone is behind by {by}", "Simu hii iko nyuma kwa {by}"),
  "clock.phone": m("This phone", "Simu hii"),
  "clock.real": m("Real time", "Saa ya kweli"),
  "clock.fixFirst": m("Fix it before the next parcel", "Rekebisha kabla ya kifurushi kingine"),
  "clock.why": m(
    "We cannot accept a time that has not come yet. A person has to check each record made now.",
    "Hatuwezi kukubali saa ambayo haijafika. Mtu atalazimika kuangalia kila rekodi ya sasa.",
  ),
  "clock.why.behind": m(
    "Codes may look too old or too new on this phone, and each record shows the wrong time.",
    "Misimbo inaweza kuonekana ya zamani au mpya mno kwenye simu hii, na kila rekodi inaonyesha saa isiyo sahihi.",
  ),
  "clock.1": m("Open the date and time settings.", "Fungua mipangilio ya tarehe na saa."),
  "clock.2": m("Turn on “Set time automatically”.", "Washa “Set time automatically”."),
  "clock.3": m("Come back here, and send once.", "Rudi hapa, na utume mara moja."),
  "clock.goOn": m("I cannot fix it: go on", "Siwezi: endelea"),
  "stopped.title": m("Recording has stopped", "Kurekodi kumesimama"),
  "stopped.stop": m("Stop working with this phone", "Acha kufanya kazi na simu hii"),
  "stopped.COPY": m(
    "This phone’s records and ours do not match. It can happen after a repair or a copy to a new phone.",
    "Rekodi za simu hii na zetu hazilingani. Inaweza kutokea baada ya ukarabati au kunakili kwenda simu mpya.",
  ),
  "stopped.REVOKED": m(
    "Someone said it was lost, or your carrier stopped it.",
    "Mtu alisema imepotea, au kampuni yako iliisimamisha.",
  ),
  "stopped.DAMAGED": m(
    "Some records on this phone cannot be read any more.",
    "Baadhi ya rekodi kwenye simu hii hazisomeki tena.",
  ),
  "stopped.unsent.one": m(
    "{n} record is only on this phone. A person has to look at it.",
    "Rekodi {n} iko kwenye simu hii tu. Lazima mtu aiangalie.",
  ),
  "stopped.unsent.other": m(
    "{n} records are only on this phone. A person has to look at them.",
    "Rekodi {n} ziko kwenye simu hii tu. Lazima mtu aziangalie.",
  ),
  "stopped.nothing": m("Nothing is deleted.", "Hakuna kilichofutwa."),
  "record.title": m("My record", "Rekodi yangu"),
  "record.all": m("All", "Zote"),
  "record.needsMe": m("Needs me {n}", "Zinanihitaji {n}"),
  "record.none": m("Nothing here yet", "Hakuna kitu hapa bado"),
  "record.noneMine": m("Nothing needs you", "Hakuna kinachokuhitaji"),
  "record.none.line": m(
    "Each thing you do with a parcel shows here. It is your proof.",
    "Kila unachofanya na kifurushi huonekana hapa. Ni ushahidi wako.",
  ),
  "record.older": m("Show older ones", "Onyesha za zamani"),
  "record.needs": m("A record needs you", "Rekodi inakuhitaji"),
  "record.tooOld": m(
    "This phone does not keep this record any more. Support has it.",
    "Simu hii haihifadhi rekodi hii tena. Huduma inayo.",
  ),
  "record.when": m("When", "Wakati"),
  "record.number": m("Record number", "Namba ya rekodi"),
  "record.why": m("Why", "Kwa nini"),
  "record.holder": m("Who holds it now", "Nani anacho sasa"),
  "record.holder.line": m(
    "We are not sure yet. Support decides, from both records. If it is in your bag, tell them now.",
    "Hatuna uhakika bado. Huduma itaamua kutoka rekodi zote mbili. Kama kiko kwenye mfuko wako, waambie sasa.",
  ),
  "state.WAITING": m(
    "It is safe here. Our system does not know it yet.",
    "Iko salama hapa. Mfumo wetu haujui bado.",
  ),
  "state.SENT": m("Our system has it. It has not said more.", "Mfumo wetu unayo. Haujasema zaidi."),
  "state.CONFIRMED": m("Our system has it and agrees.", "Mfumo wetu unayo na unakubali."),
  "state.UNCONFIRMED": m(
    "The other side has not recorded it yet. You still answer for the parcel.",
    "Upande mwingine haujairekodi bado. Kifurushi bado ni jukumu lako.",
  ),
  "state.DECIDED": m(
    "Our office has looked at it and decided. Support can tell you what and why.",
    "Ofisi yetu imeitazama na kuamua. Huduma inaweza kukuambia nini na kwa nini.",
  ),
  "change.gone": m(
    "Parcel {ending} is on record with someone else now",
    "Kifurushi {ending} sasa kiko kwenye rekodi ya mtu mwingine",
  ),
  "change.back": m(
    "Parcel {ending} is on record with you",
    "Kifurushi {ending} kiko kwenye rekodi yako",
  ),
  "change.gone.phone": m(
    "Another phone recorded that it left you.",
    "Simu nyingine ilirekodi kuwa kimetoka kwako.",
  ),
  "change.gone.person": m(
    "Our office wrote it down: {time}.",
    "Ofisi yetu iliandika hivyo: {time}.",
  ),
  "change.gone.decided": m("Our office decided it.", "Ofisi yetu iliamua hivyo."),
  "change.gone.here": m(
    "If it is still with you, keep it and call support.",
    "Kama bado kiko nawe, kaa nacho na upige simu ya huduma.",
  ),
  "change.back.phone": m(
    "Another phone recorded that you have it. You answer for it.",
    "Simu nyingine ilirekodi kuwa unacho. Unakijibikia.",
  ),
  "change.back.person": m(
    "Our office wrote it down: {time}. You answer for it.",
    "Ofisi yetu iliandika hivyo: {time}. Unakijibikia.",
  ),
  "change.back.decided": m(
    "Our office decided that it stayed with you. You answer for it.",
    "Ofisi yetu iliamua kuwa kilibaki kwako. Unakijibikia.",
  ),
  "change.back.notHere": m(
    "If it is not with you, call support now.",
    "Kama hakiko nawe, piga simu ya huduma sasa.",
  ),
  "change.read": m("I have read this", "Nimesoma hii"),
  "state.REFUSED": m(
    "Both records are kept. Nothing is deleted.",
    "Rekodi zote mbili zimehifadhiwa. Hakuna kilichofutwa.",
  ),
  "kind.COLLECT": m("Collected", "Kilikusanywa"),
  "kind.TRANSFER": m("Passed on", "Kilipokezwa"),
  "kind.HANDOVER": m("Handed over", "Kilikabidhiwa"),
  "kind.RETURN": m("On its way back", "Kinarudishwa"),
  "kind.RETURN_HANDOVER": m("Returned to the seller", "Kilirudishwa kwa muuzaji"),
  "kind.ATTEMPT_FAILED": m("Could not deliver", "Haikuwezekana kupeleka"),
  "kind.RECIPIENT_REFUSED": m("The buyer does not want it", "Mnunuzi hakitaki"),
  "kind.CODE_REJECTED": m("A code did not match", "Msimbo haukulingana"),
  "kind.PAYMENT_CLAIMED": m("The buyer said they paid", "Mnunuzi alisema amelipa"),
  "kind.MANUAL": m("From paper", "Kutoka karatasi"),
  "kind.ON_DUTY": m("Change of duty", "Mabadiliko ya zamu"),
  "kind.PUT_BACK": m("Given back after the hand-over", "Kilirudishwa baada ya kukabidhiwa"),
  "kind.OTHER": m("Another record", "Rekodi nyingine"),
  "why.NOT_HOLDER": m(
    "Someone else is on record as holding this parcel.",
    "Mtu mwingine ndiye aliye kwenye rekodi kuwa na kifurushi hiki.",
  ),
  "why.GRANT_REUSED": m("This code was used once before.", "Msimbo huu ulitumika mara moja awali."),
  "why.BAD_GRANT": m(
    "The code was too old or had been replaced.",
    "Msimbo ulikuwa wa zamani au ulibadilishwa.",
  ),
  "why.BAD_TIME": m(
    "This phone’s clock was ahead. We cannot accept a time that has not come yet.",
    "Saa ya simu hii ilikuwa mbele. Hatuwezi kukubali saa ambayo haijafika.",
  ),
  "why.REVOKED_DEVICE": m("This phone had been stopped.", "Simu hii ilikuwa imesimamishwa."),
  "why.DEVICE_NOT_ACTIVE": m(
    "This phone was paused at that time.",
    "Simu hii ilikuwa imesitishwa wakati huo.",
  ),
  "why.WRONG_DEVICE": m(
    "This phone may not record that for this parcel.",
    "Simu hii haiwezi kurekodi hilo kwa kifurushi hiki.",
  ),
  "why.AFTER_TERMINAL": m(
    "The parcel had already reached its end.",
    "Kifurushi kilikuwa tayari kimefika mwisho wake.",
  ),
  "why.WRONG_STATE": m(
    "Something was still open, such as a payment or a complaint.",
    "Kuna jambo lilikuwa bado wazi, kama malipo au malalamiko.",
  ),
  "why.OTHER": m(
    "Our system gave a reason that this app does not know. Ask support.",
    "Mfumo wetu ulitoa sababu ambayo programu hii haiijui. Uliza huduma.",
  ),
  "side.title": m("My side of it", "Upande wangu"),
  "side.add": m("Add what happened", "Ongeza kilichotokea"),
  "side.GAVE_WITH_CODE": m(
    "I gave it to the person, with the code",
    "Nilimpa mtu huyo, kwa msimbo",
  ),
  "side.LEFT_AT_SHOP": m("I left it at a shop", "Nilikiacha dukani"),
  "side.STILL_HAVE_IT": m("It is still with me", "Bado ninacho"),
  "side.DO_NOT_KNOW": m("I do not know", "Sijui"),
  "side.send": m("Send my side", "Tuma upande wangu"),
  "side.sent": m("Sent to support", "Imetumwa kwa huduma"),
  "side.sent.line": m("A person reads it before they decide.", "Mtu ataisoma kabla ya kuamua."),
  "side.call": m(
    "The app cannot send it yet. Call support and say it.",
    "Programu haiwezi kuituma bado. Piga simu ya huduma na uiseme.",
  ),
  "record.by": m("On duty", "Aliyekuwa zamu"),
} as const;
