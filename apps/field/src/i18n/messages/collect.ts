import { m } from "../message";

export const collect = {
  "collect.title": m("Collect", "Kusanya"),
  "collect.here": m("To collect here: {n}", "Vya kukusanya hapa: {n}"),
  "collect.have": m("You have it", "Unacho"),
  "collect.nextCode": m("Next: the seller’s code", "Kinachofuata: msimbo wa muuzaji"),
  "collect.wrong": m("That code is not right", "Msimbo huo si sahihi"),
  "collect.wrong.line": m(
    "Check that it is the code for the parcel ending {ending}.",
    "Hakikisha ni msimbo wa kifurushi kinachoishia {ending}.",
  ),
  "collect.wrong.tries": m(
    "Tries left: {n}. Check that it is the code for the parcel ending {ending}.",
    "Majaribio yaliyobaki: {n}. Hakikisha ni msimbo wa kifurushi kinachoishia {ending}.",
  ),
  "collect.locked.line": m(
    "Too many tries. Do not take the parcel.",
    "Majaribio yamezidi. Usichukue kifurushi.",
  ),
  "collect.locked.say": m(
    "The code is locked to keep your parcel safe. Support will send you a new one.",
    "Msimbo umefungwa ili kulinda kifurushi chako. Huduma itakutumia mpya.",
  ),
  "collect.expired.line": m(
    "The seller can ask for a new one in their portal.",
    "Muuzaji anaweza kuomba mpya kwenye tovuti yake.",
  ),
  "collect.expired.say": m(
    "Your code has run out. Please open your booking and ask for a new one.",
    "Msimbo wako umeisha muda. Tafadhali fungua oda yako na uombe mpya.",
  ),
  "collect.used.line": m(
    "Do not take the parcel. Two parcels may have been mixed up.",
    "Usichukue kifurushi. Huenda vifurushi viwili vimechanganywa.",
  ),
  "collect.noCheck.say": m(
    "Your code may be fine. My phone cannot check it now. I leave the parcel with you.",
    "Msimbo wako unaweza kuwa sawa. Simu yangu haiwezi kuuhakiki sasa. Ninakuachia kifurushi.",
  ),
  "collect.notSaved": m("Not saved. Do not take it yet", "Haijahifadhiwa. Usikichukue bado"),
  "collect.notSaved.theirs": m(
    "The parcel still belongs with the seller.",
    "Kifurushi bado kiko kwa muuzaji.",
  ),
  "collect.fee": m("Not paid yet", "Bado haijalipwa"),
  "collect.fee.say": m(
    "Please pay the fee in your portal. I can take it as soon as it shows as paid.",
    "Tafadhali lipa ada kwenye tovuti yako. Ninaweza kukichukua mara tu itakapoonekana imelipwa.",
  ),
  "collect.youHaveIt": m("You have it", "Unacho"),
  "collect.goesTo": m("Goes to", "Kinakwenda"),
  "collect.goesTo.unknown": m(
    "Read the label. This phone does not know yet",
    "Soma lebo. Simu hii haijui bado",
  ),
  "collect.yours": m(
    "From now on you answer for this parcel.",
    "Kuanzia sasa kifurushi hiki ni jukumu lako.",
  ),
  "collect.scanNext": m("Scan the next one", "Skani kinachofuata"),
  "collect.doneHere": m("Done here", "Nimemaliza hapa"),
  "collect.nothingReady": m("The seller has nothing ready", "Muuzaji hana kilicho tayari"),
  "sellerNoCode.say": m(
    "Please open your booking. The code is there, and you can ask for a new one.",
    "Tafadhali fungua oda yako. Msimbo uko hapo, na unaweza kuomba mpya.",
  ),
  "sellerNoCode.line": m(
    "No code, no parcel. It stays with the seller.",
    "Bila msimbo, hakuna kifurushi. Kinabaki kwa muuzaji.",
  ),
  "return.title": m("Return to the seller", "Rudisha kwa muuzaji"),
  "return.done": m("The seller has it back", "Muuzaji amekirudishiwa"),
  "measure.title": m("Measure it first", "Kipime kwanza"),
  "measure.booked": m(
    "{number}. Booked as {size}, up to {kg} kg.",
    "{number}. Kimewekwa kama {size}, hadi kilo {kg}.",
  ),
  "measure.leeway": m(
    "In centimetres. Up to 1 cm and 0.5 kg over is fine.",
    "Kwa sentimita. Kuzidi hadi sm 1 na kilo 0.5 ni sawa.",
  ),
  "measure.long": m("Long", "Urefu"),
  "measure.wide": m("Wide", "Upana"),
  "measure.high": m("High", "Kimo"),
  "measure.kg": m("Weight in kg", "Uzito kwa kilo"),
  "measure.haveNone": m("I have no scale", "Sina mizani"),
  "measure.haveOne": m("I have a scale", "Nina mizani"),
  "measure.noScale": m("Leave the weight empty", "Acha uzito wazi"),
  "measure.noScale.line": m(
    "Only a person with a scale may write a weight. If it feels far too heavy, do not take it.",
    "Mwenye mizani tu ndiye anaweza kuandika uzito. Kikihisi kizito mno, usikichukue.",
  ),
  "measure.check": m("Check it", "Hakiki"),
  "measure.wrong": m("Something is wrong with it", "Kuna tatizo nacho"),
  "measure.again": m("Measure again, together", "Pimeni tena pamoja"),
  "measure.size": m("Booked size", "Saizi iliyowekwa"),
  "measure.upTo": m("Booked weight", "Uzito uliowekwa"),
  "measure.found": m("Found", "Kilichopimwa"),
  "measure.cm": m("{sides} cm", "sm {sides}"),
  "measure.weight": m("{kg} kg", "kilo {kg}"),
  "measure.fits": m("Fits", "Inatosha"),
  "measure.over": m("Too much", "Imezidi"),
  "measure.notWeighed": m("Not weighed", "Hakikupimwa uzito"),
  "measure.ok": m("It matches", "Inalingana"),
  "measure.ok.line": m(
    "You can take it when the seller gives the code.",
    "Unaweza kukichukua muuzaji akitoa msimbo.",
  ),
  "measure.stop": m("Do not take it yet", "Usikichukue bado"),
  "measure.stop.line": m(
    "It stays with the seller. Nothing is recorded as taken.",
    "Kinabaki kwa muuzaji. Hakuna kilichorekodiwa kuwa kimechukuliwa.",
  ),
  "measure.say": m(
    "This parcel is bigger or heavier than you booked. You booked {name}, up to {kg} kg. I have not taken it. You can change the booking or keep it.",
    "Kifurushi hiki ni kikubwa au kizito kuliko ulichoweka. Uliweka {name}, hadi kilo {kg}. Sijakichukua. Unaweza kubadilisha oda au kubaki nacho.",
  ),
  "measure.unknown": m("This phone does not know what was booked", "Simu hii haijui kilichowekwa"),
  "measure.unknown.line": m(
    "So it cannot check the size or the weight. If it looks too big for your vehicle, leave it with the seller.",
    "Kwa hiyo haiwezi kuhakiki saizi au uzito. Kikionekana kikubwa mno kwa chombo chako, kiache kwa muuzaji.",
  ),
  "outside.title": m("Look at the outside", "Angalia nje"),
  "outside.closed": m(
    "Closed well, no holes or wet marks",
    "Kimefungwa vizuri, hakina matundu wala unyevu",
  ),
  "outside.label": m("The label is on it and can be read", "Lebo ipo na inasomeka"),
  "damaged.title": m("Do not take it like this", "Usikichukue hivi"),
  "damaged.line": m(
    "You have not taken it yet, so you do not answer for it.",
    "Hujakichukua bado, kwa hiyo si jukumu lako.",
  ),
  "damaged.say": m(
    "This parcel is not closed well, or the label cannot be read. Please pack it again. Then I can take it.",
    "Kifurushi hiki hakijafungwa vizuri, au lebo haisomeki. Tafadhali kifunge tena. Kisha ninaweza kukichukua.",
  ),
  "damaged.packed": m("It is packed again now", "Sasa kimefungwa tena"),
  "mayNot.OTHER_RIDER": m("This label is not on your list", "Lebo hii haipo kwenye orodha yako"),
  "mayNot.OTHER_RIDER.line": m(
    "Do not take it. It may be for another rider.",
    "Usikichukue. Huenda ni cha mwingine.",
  ),
  "mayNot.FEE": m("Not paid yet", "Bado haijalipwa"),
  "mayNot.FEE.line": m(
    "The seller has not paid our fee, so it cannot travel. You never take money for it.",
    "Muuzaji hajalipa ada yetu, kwa hiyo hakiwezi kusafiri. Usichukue pesa kamwe.",
  ),
  "mayNot.FEE.say": m(
    "Please pay the fee in your portal. I can take it as soon as it shows as paid.",
    "Tafadhali lipa ada kwenye tovuti yako. Ninaweza kukichukua mara tu itakapoonekana imelipwa.",
  ),
  "mayNot.FIRST_PARCEL": m("Not for you to take", "Si cha kuchukua"),
  "mayNot.FIRST_PARCEL.line": m(
    "This seller is new. Their first parcels are opened and checked at a shop, before anyone carries them.",
    "Muuzaji huyu ni mpya. Vifurushi vyake vya kwanza hufunguliwa na kukaguliwa dukani, kabla ya kubebwa.",
  ),
  "mayNot.FIRST_PARCEL.say": m(
    "This one goes to the shop first. They open it with you and check it. It takes a few minutes.",
    "Hiki kinaenda dukani kwanza. Watakifungua nawe na kukikagua. Inachukua dakika chache.",
  ),
  "notCollected.title": m("Not collected", "Hakikukusanywa"),
  "notCollected.packed": m("Not packed yet", "Bado hakijafungwa"),
  "notCollected.closed": m("The shop is closed", "Duka limefungwa"),
  "notCollected.nobody": m("Nobody is here", "Hakuna mtu hapa"),
  "notCollected.later": m("The seller does not want to send it now", "Muuzaji hataki kutuma sasa"),
  "notCollected.other": m("Something else", "Sababu nyingine"),
  "notCollected.stays": m(
    "The parcels stay with the seller. You answer for nothing here.",
    "Vifurushi vinabaki kwa muuzaji. Huna jukumu lolote hapa.",
  ),
  "notCollected.save": m("Save: not collected", "Hifadhi: hakikukusanywa"),
  "notCollected.cannot": m("This cannot be recorded yet", "Hii haiwezi kurekodiwa bado"),
  "notCollected.cannot.line": m(
    "Our system has no place for it. Call support, so that your trip is known.",
    "Mfumo wetu hauna nafasi yake. Piga simu ya huduma, ili safari yako ijulikane.",
  ),
  "bringBack.title": m("Bring this one back", "Kirudishe hiki"),
  "bringBack.line": m(
    "The seller cancelled at {cancelled}. You took it at {taken}, before your phone heard. That is not your mistake.",
    "Muuzaji alifuta saa {cancelled}. Ulikichukua saa {taken}, kabla simu yako haijapata habari. Hilo si kosa lako.",
  ),
} as const;
