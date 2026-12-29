import { m } from "../message";

export const closing = {
  "close.title": m("End the day", "Maliza siku"),
  "close.open": m("Still open", "Bado wazi"),
  "close.none": m("Nothing changed on the shelves today", "Hakuna kilichobadilika kwenye rafu leo"),
  "close.none.line": m("There is nothing to count.", "Hakuna cha kuhesabu."),
  "close.count.one": m("Look at {n} shelf", "Angalia rafu {n}"),
  "close.count.other": m("Look at {n} shelves", "Angalia rafu {n}"),
  "close.count.line": m(
    "Only the ones where something came, went or was missing today. Leave the others.",
    "Zile tu ambazo kitu kilikuja, kilitoka au kilikosekana leo. Ziache nyingine.",
  ),
  "close.full": m("Today is quiet: count every shelf", "Leo ni tulivu: hesabu kila rafu"),
  "close.full.line": m(
    "We ask for this about once a week. No time? Then only the shelves that changed.",
    "Tunaomba hivi karibu mara moja kwa wiki. Huna muda? Basi rafu zilizobadilika tu.",
  ),
  "close.full.not": m("Only the shelves that changed", "Rafu zilizobadilika tu"),
  "close.start": m("Start to count", "Anza kuhesabu"),
  "close.now": m("Close the day", "Funga siku"),
  "close.shelf": m("How many are on this shelf?", "Viko vingapi kwenye rafu hii?"),
  "close.of": m("{n} of {of}", "{n} kati ya {of}"),
  "close.noShelf": m("Not on a shelf yet", "Bado si kwenye rafu"),
  "close.again": m("Count once more", "Hesabu tena"),
  "close.again.line": m(
    "The list has another number. Look behind the large ones.",
    "Orodha ina namba nyingine. Angalia nyuma ya vikubwa.",
  ),
  "close.fewer": m("Which of these do you see?", "Unaona vipi kati ya hivi?"),
  "close.fewer.line": m(
    "The last 5 digits. Tap each one that is there.",
    "Tarakimu 5 za mwisho. Gusa kila kilichopo.",
  ),
  "close.fewer.rest.one": m("{n} is not there", "{n} hakipo"),
  "close.fewer.rest.other": m("{n} are not there", "{n} havipo"),
  "close.fewer.all": m("All are there", "Vyote vipo"),
  "close.more": m("Scan each one on this shelf", "Skani kila kilicho kwenye rafu hii"),
  "close.more.line": m(
    "There is more here than on the list. A scan puts a parcel from another shelf right.",
    "Kuna zaidi hapa kuliko kwenye orodha. Kuskani kunarekebisha kifurushi cha rafu nyingine.",
  ),
  "close.more.moved": m("{ending} is on this shelf now", "{ending} sasa kiko kwenye rafu hii"),
  "close.more.right": m("{ending} is right here", "{ending} kiko mahali pake"),
  "close.more.unknown": m(
    "{ending} is on no list of this phone",
    "{ending} hakipo kwenye orodha ya simu hii",
  ),
  "close.more.unknown.line": m(
    "Keep it apart, and call support with the number. Do not give it to anyone.",
    "Kiweke kando, na upige simu ya huduma ukiwa na namba. Usimpe mtu yeyote.",
  ),
  "close.look": m("Last one: is this parcel there?", "La mwisho: je, kifurushi hiki kipo?"),
  "close.look.line": m(
    "The number of parcels can be right and one of them wrong. So we look at one.",
    "Idadi inaweza kuwa sawa na kimoja kiwe si chenyewe. Kwa hiyo tunaangalia kimoja.",
  ),
  "close.look.yes": m("Yes, it is there", "Ndiyo, kipo"),
  "close.look.no": m("No, it is not", "Hapana, hakipo"),
  "close.done": m("The day is closed", "Siku imefungwa"),
  "close.done.by": m("{time}, by {name}", "{time}, na {name}"),
  "close.here": m("Here now", "Vilivyo hapa"),
  "close.unconfirmed": m("Not confirmed", "Havijathibitishwa"),
  "close.lost": m("Not found", "Havijapatikana"),
  "close.notSent": m("Not sent yet", "Havijatumwa bado"),
  "close.lost.line": m(
    "Call support about it tomorrow morning at the latest.",
    "Piga simu ya huduma kuihusu kesho asubuhi, si zaidi.",
  ),
  "close.charger": m(
    "Leave the phone where it has network. Open this app in the morning: then it sends and gets news.",
    "Acha simu palipo na mtandao. Fungua programu hii asubuhi: hapo itatuma na kupata habari.",
  ),
} as const;
