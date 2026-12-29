import { m } from "../message";

export const start = {
  "start.step": m("Step {n} of 3", "Hatua ya {n} kati ya 3"),
  "start.paper": m(
    "Use paper for new hand-overs until this phone works again.",
    "Tumia karatasi kwa makabidhiano mapya hadi simu hii ifanye kazi tena.",
  ),
  "pad.check": m("Check", "Hakiki"),
  "signIn.title": m("Sign in", "Ingia"),
  "signIn.for": m(
    "For riders, and for staff at shops, desks and hubs.",
    "Kwa waendesha pikipiki, na wahudumu wa maduka, madawati na vituo.",
  ),
  "signIn.phone": m("Your phone number", "Namba yako ya simu"),
  "signIn.phone.hint": m("For example 0712 345 678", "Kwa mfano 0712 345 678"),
  "signIn.phone.bad": m(
    "This is not a Kenyan mobile number. Check each digit.",
    "Hii si namba ya simu ya mkononi ya Kenya. Angalia kila tarakimu.",
  ),
  "signIn.sms": m(
    "We send a code by SMS to that number.",
    "Tunatuma msimbo kwa SMS kwa namba hiyo.",
  ),
  "signIn.send": m("Send me a code", "Nitumie msimbo"),
  "signIn.taken": m("My phone and SIM were taken", "Simu na laini yangu zimechukuliwa"),
  "signIn.code": m("Type the code", "Andika msimbo"),
  "signIn.code.sent": m(
    "If the number ending {ending} may use this app, we have sent a code to it.",
    "Ikiwa namba inayoishia {ending} inaruhusiwa kutumia programu hii, tumetuma msimbo.",
  ),
  "signIn.newCode": m("Send me a new code", "Nitumie msimbo mpya"),
  "signIn.notRight": m("This code does not work", "Msimbo huu haufanyi kazi"),
  "signIn.notRight.line": m(
    "It is wrong or too old. Use the newest SMS.",
    "Si sahihi au umepitwa na wakati. Tumia SMS mpya zaidi.",
  ),
  "signIn.noNetwork": m("You need network to sign in", "Unahitaji mtandao kuingia"),
  "signIn.noNetwork.line": m(
    "After that, the app works without it.",
    "Baada ya hapo, programu hufanya kazi bila mtandao.",
  ),
  "signIn.noAnswer": m(
    "No answer came. Type the code again. If it was used, ask for a new one.",
    "Hakuna jibu lililokuja. Andika msimbo tena. Ukiwa umetumika, omba mpya.",
  ),
  "signIn.wait": m("Wait until {time}", "Subiri hadi {time}"),
  "signIn.wait.line": m(
    "There were too many tries. This keeps the account safe.",
    "Majaribio yamekuwa mengi. Hii hulinda akaunti.",
  ),
  "signIn.broken": m("Sign in is not working", "Kuingia hakufanyi kazi"),
  "signIn.broken.line": m(
    "The problem is with us, not with your number.",
    "Tatizo liko kwetu, si kwa namba yako.",
  ),
  "taken.title": m("Phone and SIM taken", "Simu na laini zimechukuliwa"),
  "taken.heading": m("Call us from any phone", "Tupigie kutoka simu yoyote"),
  "taken.line": m(
    "The code goes to your own SIM, so you cannot sign in now. You do not need to.",
    "Msimbo huenda kwa laini yako, kwa hiyo huwezi kuingia sasa. Huhitaji kuingia.",
  ),
  "taken.1": m("Say your name and who you ride for.", "Taja jina lako na unayemfanyia kazi."),
  "taken.2": m(
    "We stop the old phone while you talk.",
    "Tunasimamisha simu ya zamani mkiwa mnaongea.",
  ),
  "taken.3": m(
    "We tell you what to do with each parcel.",
    "Tunakuambia la kufanya kwa kila kifurushi.",
  ),
  "taken.records": m("Records that were not sent", "Rekodi ambazo hazikutumwa"),
  "taken.records.line": m(
    "A person looks at them. Tell us what you remember.",
    "Mtu atazikagua. Tuambie unachokumbuka.",
  ),
  "old.title": m("Update the app first", "Sasisha programu kwanza"),
  "old.line": m("This version cannot sign in any more.", "Toleo hili haliwezi kuingia tena."),
  "old.safe": m(
    "Your parcels and records stay on the phone.",
    "Vifurushi na rekodi zako hubaki kwenye simu.",
  ),
  "old.update": m("Update", "Sasisha"),
  "pair.title": m("Make this your work phone", "Fanya hii kuwa simu yako ya kazi"),
  "pair.means": m("What this means", "Maana yake"),
  "pair.keeps": m(
    "It keeps your parcels, even with no network",
    "Huhifadhi vifurushi vyako, hata bila mtandao",
  ),
  "pair.signs": m(
    "It signs each record, so nobody can write one in your name",
    "Hutia sahihi kila rekodi, ili mtu asiandike kwa jina lako",
  ),
  "pair.one": m(
    "You can have one work phone at a time",
    "Unaweza kuwa na simu moja ya kazi kwa wakati",
  ),
  "pair.for": m("Your name", "Jina lako"),
  "pair.other": m("Did you have another work phone?", "Ulikuwa na simu nyingine ya kazi?"),
  "pair.other.line": m(
    "It may have records that were not sent. Open it where there is network first.",
    "Inaweza kuwa na rekodi ambazo hazikutumwa. Ifungue kwanza palipo na mtandao.",
  ),
  "pair.use": m("Use this phone", "Tumia simu hii"),
  "pair.not": m("Not this one", "Si hii"),
  "pair.noNetwork": m("We do not know yet if it worked", "Hatujui bado kama imefaulu"),
  "pair.noNetwork.line": m(
    "No answer came. Try again when there is network. It cannot be done twice.",
    "Hakuna jibu lililokuja. Jaribu tena palipo na mtandao. Haiwezi kufanyika mara mbili.",
  ),
  "pair.full.line": m(
    "This phone could not keep what it needs. Delete a video or two, then try again.",
    "Simu hii haikuweza kuhifadhi inachohitaji. Futa video moja au mbili, kisha jaribu tena.",
  ),
  "pair.broken": m("This phone could not be paired", "Simu hii haikuweza kuunganishwa"),
  "pairWait.title": m("Someone has to approve this phone", "Mtu lazima aidhinishe simu hii"),
  "pairWait.line": m(
    "You had a work phone before. A person checks that this one is really yours.",
    "Ulikuwa na simu ya kazi hapo awali. Mtu anahakikisha kwamba hii ni yako kweli.",
  ),
  "pairWait.1": m("Call support and say your name.", "Piga simu ya huduma na utaje jina lako."),
  "pairWait.2": m(
    "They ask when you last used the old phone.",
    "Watauliza ulitumia simu ya zamani lini.",
  ),
  "pairWait.3": m("Then this phone can check codes.", "Kisha simu hii inaweza kuhakiki misimbo."),
  "pairWait.old": m("The old phone stops", "Simu ya zamani itasimama"),
  "pairWait.old.line": m(
    "It may have records that were not sent. Send them first if you still have it.",
    "Inaweza kuwa na rekodi ambazo hazikutumwa. Zitume kwanza ikiwa bado unayo.",
  ),
  "pairWait.again": m("Ask again", "Uliza tena"),
  "keyLost.title": m("Pair this phone again", "Unganisha simu hii tena"),
  "keyLost.what": m(
    "This phone lost its security key",
    "Simu hii imepoteza ufunguo wake wa usalama",
  ),
  "keyLost.notYou": m(
    "This can happen to any phone. You did nothing wrong.",
    "Hii inaweza kutokea kwa simu yoyote. Hukukosea.",
  ),
  "keyLost.nothing": m(
    "Every record was sent. You can pair again now.",
    "Kila rekodi ilitumwa. Unaweza kuunganisha tena sasa.",
  ),
  "keyLost.unsent.one": m("{n} record is not sent yet", "Rekodi {n} haijatumwa bado"),
  "keyLost.unsent.other": m("{n} records are not sent yet", "Rekodi {n} hazijatumwa bado"),
  "keyLost.unsent.line": m(
    "They stay on this phone and go to our office later, from the new pairing. Do not delete the app.",
    "Zinabaki kwenye simu hii na zitatumwa ofisini kwetu baadaye, baada ya kuunganisha tena. Usifute programu.",
  ),
  "keyLost.gone": m("The records on this phone are gone", "Rekodi kwenye simu hii zimepotea"),
  "keyLost.gone.line": m(
    "Call support too. They ask what you did since the last sync.",
    "Piga simu ya huduma pia. Watauliza ulichofanya tangu usawazishaji wa mwisho.",
  ),
  "keyLost.approve": m(
    "Our office has to say yes to this phone again. Until then you cannot check codes.",
    "Ofisi yetu lazima iikubali simu hii tena. Hadi wakati huo huwezi kuhakiki misimbo.",
  ),
  "keyLost.pair": m("Pair this phone", "Unganisha simu hii"),
  "locked.title": m("Contact support", "Wasiliana na huduma"),
  "locked.what": m("The app cannot open its records", "Programu haiwezi kufungua rekodi zake"),
  "locked.line": m(
    "They are still on this phone. The app has stopped recording.",
    "Bado ziko kwenye simu hii. Programu imeacha kurekodi.",
  ),
  "stop.do": m("Do this", "Fanya hivi"),
  "stop.keep": m(
    "Keep the phone. Do not delete the app or clear its data.",
    "Tunza simu. Usifute programu wala data yake.",
  ),
  "stop.call": m(
    "Call support and read out the number below.",
    "Piga simu ya huduma na usome namba iliyo hapa chini.",
  ),
  "stop.other": m(
    "Go on with another phone or the paper list.",
    "Endelea na simu nyingine au orodha ya karatasi.",
  ),
  "cannotTell.title": m("The phone did not answer", "Simu haikujibu"),
  "cannotTell.line": m(
    "Its safe storage is busy. Nothing is lost. Try again, or restart the phone.",
    "Hifadhi yake salama ina shughuli. Hakuna kilichopotea. Jaribu tena, au washa simu upya.",
  ),
  "another.title": m("This is someone else’s work phone", "Hii ni simu ya kazi ya mtu mwingine"),
  "another.line": m(
    "Each work phone signs for one person. Use your own, or ask support to change this one.",
    "Kila simu ya kazi hutia sahihi kwa mtu mmoja. Tumia yako, au iombe huduma ibadilishe hii.",
  ),
  "another.records": m(
    "Their records stay on this phone.",
    "Rekodi zake zinabaki kwenye simu hii.",
  ),
  "another.back": m("Sign in as someone else", "Ingia kama mtu mwingine"),
  "noServer.title": m("This build is not set up", "Toleo hili halijawekwa tayari"),
  "noServer.line": m(
    "It names no server that it may use. Install the app from the place you were given.",
    "Halina seva inayoruhusiwa. Sakinisha programu kutoka mahali ulipoelekezwa.",
  ),
  "pair.shop.keeps": m(
    "The phone keeps the shop’s records, also without network.",
    "Simu inahifadhi rekodi za duka, hata bila mtandao.",
  ),
  "pair.shop.signs": m(
    "Each record says it comes from this shop, and who served.",
    "Kila rekodi inasema imetoka duka hili, na nani alihudumu.",
  ),
  "pair.shop.belongs": m(
    "The phone belongs to the shop, not to you. Everyone who works here signs in with their own number.",
    "Simu ni ya duka, si yako. Kila anayefanya kazi hapa anaingia kwa namba yake mwenyewe.",
  ),
} as const;
