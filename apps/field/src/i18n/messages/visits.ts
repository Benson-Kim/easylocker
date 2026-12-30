import { m } from "../message";

export const visits = {
  "more.visits": m("My visits and pay", "Ziara zangu na malipo"),
  "visits.title": m("My visits and pay", "Ziara zangu na malipo"),
  "visits.what": m(
    "Every stop where nobody took the parcel, and whether it counts for your pay. No amounts are shown here.",
    "Kila kituo ambapo hakuna aliyechukua kifurushi, na kama kinahesabiwa kwa malipo yako. Hapa hakuna kiasi cha pesa.",
  ),
  "visits.none": m("No such visit is on record", "Hakuna ziara kama hiyo kwenye rekodi"),
  "visits.none.line": m(
    "A stop comes here after you record that nobody took the parcel.",
    "Kituo huonekana hapa baada ya kurekodi kwamba hakuna aliyechukua kifurushi.",
  ),
  "visits.missing": m(
    "This server cannot show your visits yet. Your records are kept. Ask support or your carrier.",
    "Seva hii bado haiwezi kuonyesha ziara zako. Rekodi zako zimehifadhiwa. Uliza msaada au kampuni yako.",
  ),
  "visits.notSent.line": m(
    "They may be visits that are not in this list yet. They keep the time at which you saved them.",
    "Huenda ni ziara ambazo bado hazimo kwenye orodha hii. Zinabaki na muda uliozihifadhi.",
  ),
  "visits.latest": m(
    "The latest {n} are shown. Support can look up older ones.",
    "Za karibuni {n} zinaonyeshwa. Msaada unaweza kutafuta za zamani.",
  ),
  "visit.title": m("One visit", "Ziara moja"),
  "visit.gone": m("This visit is not in the list any more.", "Ziara hii haimo tena kwenye orodha."),
  "visit.DUE": m("Counts for your pay", "Inahesabiwa kwa malipo yako"),
  "visit.DUE.line": m(
    "It is paid as you agreed with whoever pays you.",
    "Inalipwa kama ulivyokubaliana na anayekulipa.",
  ),
  "visit.LOOK": m("A person still has to look at it", "Mtu bado anahitaji kuiangalia"),
  "visit.LOOK.line": m(
    "It is not a no. The record leaves a question that a phone cannot answer.",
    "Hii si hapana. Rekodi ina swali ambalo simu haiwezi kujibu.",
  ),
  "visit.NOT_DUE": m("Not counted for your pay", "Haihesabiwi kwa malipo yako"),
  "visit.NOT_DUE.line": m(
    "If that is wrong, call support. A person can decide it again.",
    "Kama si sahihi, pigia msaada. Mtu anaweza kuamua tena.",
  ),
  "visit.WITH_STOP": m("Counted once for this stop", "Kituo hiki kimehesabiwa mara moja"),
  "visit.WITH_STOP.line": m(
    "You had more than one parcel at one stop. The stop counts through another of them.",
    "Ulikuwa na vifurushi zaidi ya kimoja kwenye kituo kimoja. Kituo kinahesabiwa kupitia kingine.",
  ),
  "visit.WITH_ANOTHER": m("Counted with another visit", "Imehesabiwa pamoja na ziara nyingine"),
  "visit.WITH_ANOTHER.line": m(
    "You tried this parcel twice in a short time. The two visits count as one.",
    "Ulijaribu kifurushi hiki mara mbili kwa muda mfupi. Ziara hizo mbili zinahesabiwa kama moja.",
  ),
  "visit.why": m("Why", "Sababu"),
  "visit.missing.LEFT_EARLY": m(
    "You left before the waiting time was over",
    "Uliondoka kabla ya muda wa kusubiri kwisha",
  ),
  "visit.missing.NO_CLAIM": m(
    "The record does not say that the buyer had paid",
    "Rekodi haisemi kwamba mnunuzi alikuwa amelipa",
  ),
  "visit.missing.NOT_SAID": m(
    "The record has the reason, but not the wait and the calls",
    "Rekodi ina sababu, lakini haina muda wa kusubiri na simu",
  ),
  "visit.missing.WAIT": m(
    "The wait was shorter than asked",
    "Ulisubiri muda mfupi kuliko ulioombwa",
  ),
  "visit.missing.CALLS": m(
    "There were fewer calls than asked",
    "Simu zilikuwa chache kuliko zilizoombwa",
  ),
  "visit.missing.FAR": m(
    "The phone was far from the pin. The pin may be wrong",
    "Simu ilikuwa mbali na alama ya ramani. Huenda alama si sahihi",
  ),
  "visit.missing.HANDED_ON": m(
    "Somebody else had the parcel by then",
    "Mtu mwingine alikuwa na kifurushi wakati huo",
  ),
  "visit.missing.ONE_STOP": m(
    "Another visit of yours at that time counts already. It may be the same stop",
    "Ziara yako nyingine ya wakati huo tayari imehesabiwa. Huenda ni kituo kimoja",
  ),
  "visit.missing.OTHER": m("Another reason. Support can tell you", "Sababu nyingine. Uliza msaada"),
  "visit.decided": m("A person decided on {time}", "Mtu aliamua {time}"),
  "visit.record": m("What is on record", "Kilichorekodiwa"),
  "visit.reason": m("What happened", "Kilichotokea"),
  "visit.ended": m("Recorded", "Imerekodiwa"),
  "visit.unknown": m("Not on record", "Haipo kwenye rekodi"),
  "visit.asked": m("What is asked now", "Kinachoombwa sasa"),
  "visit.asked.wait": m("Wait", "Subiri"),
  "visit.asked.near": m("Near the pin", "Karibu na alama"),
  "visit.asked.within": m("Within {n} m", "Ndani ya mita {n}"),
  "visit.open": m("Open the visit that counts", "Fungua ziara inayohesabiwa"),
  "visit.wrong": m(
    "Something wrong? Tell support the parcel number and the time.",
    "Kuna kosa? Waambie msaada nambari ya kifurushi na saa.",
  ),
  "reason.payment": m("The seller did not answer about the money", "Muuzaji hakujibu kuhusu pesa"),
  "reason.leftEarly": m("You left early", "Uliondoka mapema"),
  "reason.other": m("Another reason", "Sababu nyingine"),
} as const;
