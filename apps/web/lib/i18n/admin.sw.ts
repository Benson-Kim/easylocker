import type { adminEn } from "./admin.en";

/** Drafted during the build. Awaiting a fluent reviewer. */
export const adminSw: Record<keyof typeof adminEn, string> = {
  "admin.problem.phone": "Andika namba ya simu ya mkononi, kama 0712 345 678.",
  "admin.signInAgain.body":
    "Badiliko hili ni muhimu, kwa hivyo tunalifanya mara tu baada ya kuingia. Hakuna kilichobadilika. Utarudi hapa baadaye.",
  "admin.youChose": "Ulichagua hii",
  "admin.savedAt": "Imehifadhiwa saa {time}",
  "admin.discardChoice": "Pakia upya na uondoe nilichochagua",

  "organisation.edit": "Hariri maelezo",
  "organisation.edit.offline": "Unahitaji mtandao ili kubadilisha maelezo haya.",
  "organisation.saved.title": "Maelezo yako yamehifadhiwa",
  "organisation.saved.body": "Tunayatumia kuanzia sasa.",
  "organisation.legal.change":
    "Ni sisi tu tunaoweza kubadilisha haya, kwa sababu tuliyaangalia. Pigia huduma kwa wateja.",
  "organisation.notice.pending.title": "Tunaangalia usajili wako",
  "organisation.notice.pending.body":
    "Unaweza kutazama na kuweka till yako. Bado huwezi kutuma vifurushi.",
  "organisation.notice.suspended.title": "Shirika lako limesimamishwa",
  "organisation.notice.suspended.body": "Huwezi kutuma vifurushi. Vilivyo njiani bado vinafika.",
  "organisation.notice.closed.title": "Shirika hili limefungwa",
  "organisation.notice.closed.body": "Huwezi kutuma wala kubadilisha chochote hapa.",
  "organisation.reason": "Sababu: {reason}",
  "organisation.clash.title": "Mtu mwingine amebadilisha maelezo haya",
  "organisation.clash.body":
    "Mtu katika timu yako aliyahifadhi saa {time}. Ulichoandika bado kiko hapa, na bado hakijahifadhiwa.",
  "organisation.documents": "Hati",
  "organisation.document.noEnd": "Haina tarehe ya mwisho",
  "organisation.document.ends": "Inaisha {date}",
  "organisation.document.ended": "Iliisha {date}",
  "organisation.document.send": "Tuma mpya",
  "organisation.document.sendNamed": "Tuma mpya: {name}",

  "team.loading": "Inapakia timu yako…",
  "team.error.title": "Hatukuweza kupakia timu yako",
  "team.offline": "Unahitaji mtandao ili kubadilisha timu yako.",
  "team.pages": "Kurasa za timu",
  "team.empty.title": "Uko peke yako hapa",
  "team.empty.body":
    "Alika watu wa kukusaidia kutuma na kufuatilia vifurushi. Ukiwa na msimamizi wa pili, mtu bado anaweza kuingia ukipoteza simu yako.",
  "team.column.name": "Jina",
  "team.you": "{name} (wewe)",
  "team.role": "Jukumu",
  "team.role.both": "Msimamizi na mhudumu",
  "team.role.seller_admin": "Msimamizi",
  "team.role.seller_admin.can":
    "Hufanya yote ya mhudumu. Pia hubadilisha shirika na till yake, huona pesa zake kwetu, na huongeza au kuondoa watu.",
  "team.role.seller_admin.cannot": "Mpe tu mtu unayemwamini na till yako.",
  "team.role.seller_staff": "Mhudumu",
  "team.role.seller_staff.can":
    "Hutuma, hufuatilia na hughairi vifurushi, hujibu wanunuzi wanaosema wamelipa, na hutunza wapokeaji waliohifadhiwa.",
  "team.role.seller_staff.cannot": "Hawezi kufungua shirika, timu wala pesa zake kwetu.",
  "team.invitedOn": "Alialikwa {date}. Bado hajajibu.",
  "team.onlyAdministrator":
    "Msimamizi pekee, kwa hivyo jukumu hili lazima libaki. Mfanye mtu mwingine kuwa msimamizi pia.",
  "team.problem.name": "Andika jina lake.",
  "team.alreadyHere.title": "Mtu huyu tayari yuko hapa",
  "team.alreadyHere.body":
    "Ana jukumu hili, au mwaliko wake ambao hajaujibu. Tazama kwenye orodha.",
  "team.invite": "Alika mtu",
  "team.invite.name": "Jina lake",
  "team.invite.phoneHint": "Hakikisha naye. Yeyote anayeingia kwa namba hii anaweza kukubali.",
  "team.invite.noMessage":
    "Hatutumi ujumbe. Mwambie aingie hapa kwa namba hii: ndipo ataona mwaliko wako.",
  "team.invite.send": "Alika",
  "team.invited.title": "{name} amealikwa",
  "team.invited.body":
    "Mwambie aingie hapa kwa {phone} na akubali. Hadi hapo hawezi kufungua chochote.",
  "team.added.title": "{name} sasa ana jukumu",
  "team.added.body": "Mwenye {phone} tayari anafanya kazi hapa, na sasa pia ni: {role}.",
  "team.change": "Badilisha jukumu",
  "team.change.own": "Badilisha jukumu lako",
  "team.change.named": "Badilisha jukumu: {name}",
  "team.change.other.seller_admin":
    "{name} ataweza kubadilisha till yako na kuondoa watu, hata wewe.",
  "team.change.other.seller_staff":
    "{name} hataweza tena kufungua shirika, timu wala pesa zake kwetu. Hili linaanza mara moja.",
  "team.change.you.seller_admin": "Una jukumu hili sasa.",
  "team.change.you.seller_staff":
    "Hutaweza tena kufungua ukurasa huu, shirika wala pesa zake kwetu. Ni msimamizi mwingine tu anayeweza kurudisha.",
  "team.roleChanged.title": "Jukumu la {name} limebadilishwa",
  "team.clash.title": "Mtu mwingine amebadilisha jukumu hili",
  "team.clash.body":
    "Mtu katika timu yako alilibadilisha saa {time}. Ulichochagua bado kiko hapa, na bado hakijahifadhiwa.",
  "team.clash.role": "Jukumu la {name}",
  "team.remove.confirm": "Ondoa",
  "team.remove.named": "Mwondoe {name}",
  "team.remove.title": "Umwondoe {name}?",
  "team.remove.keep": "Mbakize kwenye timu",
  "team.remove.access":
    "{name} hataweza tena kufungua {organisation}, kuanzia sasa hivi. Akaunti yake mwenyewe inabaki.",
  "team.remove.work":
    "Kazi yake iliyobaki inabaki na timu yako: vifurushi vinaendelea vilivyosajiliwa, na yeyote kwenye timu anaweza kujibu malipo na matatizo. Vifurushi vilivyo kwenye simu yake tu havitatumwa kamwe.",
  "team.remove.records": "Rekodi zinabaki na alichofanya. Kumrudisha {name}, mwalike tena.",
  "team.removed.title": "{name} hayuko tena kwenye timu",
  "team.removed.body":
    "Hawezi tena kufungua chochote hapa. Kama alijua nenosiri au PIN mnayotumia pamoja, ibadilishe.",
  "team.withdraw.open": "Ghairi",
  "team.withdraw.named": "Ghairi mwaliko wa {name}",
  "team.withdraw.title": "Ughairi mwaliko wa {name}?",
  "team.withdraw.access": "{name} hataweza tena kuukubali. Unaweza kumwalika tena wakati wowote.",
  "team.withdraw.keep": "Acha mwaliko",
  "team.withdraw.confirm": "Ghairi mwaliko",
  "team.withdrawn.title": "Mwaliko wa {name} umeghairiwa",
  "team.withdrawn.body": "Hawezi kufungua chochote hapa.",
  "team.changed.title": "Hii ilishabadilishwa",
  "team.changed.body":
    "Mtu mwingine alibadilisha {name} wakati huo huo, au {name} amejibu sasa hivi. Badiliko lako halikufanywa. Tazama orodha hapa chini, kisha ujaribu tena.",
  "team.last.title": "Jukumu halikubadilishwa",
  "team.last.yourself": "Wewe ndiye msimamizi pekee. Mfanye mtu mwingine kuwa msimamizi kwanza.",
  "team.last.someone":
    "{name} ndiye msimamizi pekee aliyebaki. Mfanye mtu mwingine kuwa msimamizi kwanza.",

  "account.loading": "Inapakia maelezo yako…",
  "account.error.title": "Hatukuweza kupakia akaunti yako",
  "account.offline": "Unahitaji mtandao ili kubadilisha maelezo yako.",
  "account.details": "Maelezo yako",
  "account.details.change":
    "Kubadilisha jina au namba yako ya simu, pigia huduma kwa wateja. Si jina lako? Namba hii ilikuwa ya mtu mwingine kabla yako: usitumie akaunti hii, pigia huduma kwa wateja.",
  "account.name": "Jina",
  "account.phone.hint": "Ukiibadilisha, tunatuma msimbo kwenye namba mpya.",
  "account.saved": "Maelezo yako yamehifadhiwa.",
  "account.clash.title": "Ulibadilisha maelezo yako kwenye kifaa kingine",
  "account.clash.body":
    "Yalihifadhiwa saa {time}. Ulichoandika bado kiko hapa, na bado hakijahifadhiwa.",
  "account.roles": "Unachoweza kufanya",
  "account.devices": "Ulikoingia",
  "account.devices.until": "Kifaa hiki kinabaki kimeingia hadi {when}.",
  "account.devices.loading": "Inapakia vifaa vyako…",
  "account.devices.failed": "Hatukuweza kupakia vifaa vyako",
  "account.devices.this": "Kifaa hiki: {name}",
  "account.devices.now": "Kinatumika sasa",
  "account.devices.last": "Kilitumika mwisho {date}",
  "account.devices.signOut": "Ondoa: {name}",
  "account.devices.done": "{name} kimeondolewa.",
  "account.devices.unknownOne":
    "Kuna usichokijua? Ondoka kila mahali, kisha ubadilishe nenosiri lako.",
  "account.everywhere": "Ondoka kila mahali",
  "account.everywhere.hint": "Umepoteza simu, au umetumia isiyo yako? Ondoka kila mahali.",
  "account.everywhere.title": "Uondoke kwenye kila kifaa?",
  "account.everywhere.body": "Itabidi uingie tena kwenye kila kimoja, hiki pia.",
  "account.everywhere.delete": "Ondoka kila mahali na ufute",
  "account.password.has":
    "Unaweza kuingia kwa barua pepe na nenosiri, au kwa msimbo kwenye simu yako.",
  "account.password.none":
    "Unaingia kwa msimbo kwenye simu yako. Ukiwa na nenosiri unaweza pia kuingia simu yako isipokuwa na mtandao.",
  "account.password.changed": "Lilibadilishwa mwisho {date}.",
  "account.password.change": "Badilisha nenosiri",
  "account.password.set": "Weka nenosiri",
  "account.password.email": "Barua pepe unayoingia nayo",
  "account.password.emailHint": "Unaingia kwa hii pamoja na nenosiri.",
  "account.password.current": "Nenosiri la sasa",
  "account.password.next": "Nenosiri jipya",
  "account.password.showNext": "Onyesha nenosiri jipya",
  "account.password.hint":
    "Angalau herufi, tarakimu au alama 12. Maneno machache mfululizo ni rahisi kukumbuka.",
  "account.password.consequence":
    "Ukihifadhi unaondolewa kila mahali, hapa pia. Kisha unaingia kwa nenosiri jipya. Rasimu kwenye kifaa hiki zinabaki.",
  "account.password.save": "Hifadhi nenosiri jipya",
  "account.password.forget": "Silijui nenosiri langu",
  "account.password.forgotten":
    "Huhitaji la zamani ndani ya dakika 15 baada ya kuingia kwa msimbo kwenye simu yako. Andika jipya na uhifadhi.",
  "account.password.proof":
    "Kwanza onyesha kuwa namba hii ya simu ni yako: ingia kwa msimbo. Kisha una dakika 15 za kuweka nenosiri jipya. Hakuna kilichobadilika.",
  "account.password.offline": "Unahitaji mtandao ili kubadilisha nenosiri lako.",
  "account.password.unknown": "Ukiombwa kuingia, jaribu nenosiri jipya kwanza, kisha la zamani.",
  "account.password.saved.title": "Nenosiri lako limehifadhiwa",
  "account.password.saved.everywhere": "Umeondolewa kila mahali",
  "account.password.saved.body":
    "Ingia tena kwa nenosiri jipya. Aliyejua la zamani ameondolewa pia.",
  "account.password.saved.newEmail":
    "Kama barua pepe hii ni ya akaunti nyingine, hakuna kilichobadilika, na tunakuambia kwa ujumbe kwenye simu yako.",
  "account.password.saved.signIn": "Ingia",
  "account.problem.current": "Andika nenosiri ulilo nalo sasa.",
  "account.problem.next": "Andika nenosiri jipya.",
  "account.problem.wrong": "Hili si nenosiri lako la sasa. Nenosiri lako halikubadilishwa.",
  "account.problem.weak":
    "Nenosiri hili ni rahisi kukisia. Tumia angalau herufi 12, angalau 5 kati yake tofauti, na usiweke jina la barua pepe yako.",

  "choices.title": "Tunachokutumia",
  "choices.loading": "Inapakia chaguo zako…",
  "choices.error.title": "Hatukuweza kupakia chaguo zako",
  "choices.error.body": "Bado tunatuma ulichochagua awali. Jaribu tena baada ya muda.",
  "choices.intro": "Chagua jinsi kila jambo linavyokufikia. Kila kitu huonekana hapa kila wakati.",
  "choices.channel.sms": "SMS",
  "choices.channel.email": "Barua pepe",
  "choices.channel.portal": "Hapa",
  "choices.of": "{channel}: {event}",
  "choices.event.PAYMENT_CLAIMED": "Mnunuzi anasema amenilipa",
  "choices.event.DELIVERED": "Kifurushi kimefikishwa",
  "choices.event.RETURNING": "Kifurushi kinarudi",
  "choices.event.WAITING_LONG": "Kifurushi kinasubiri sana",
  "choices.event.CASE_CHANGED": "Kuna jipya kwenye tatizo",
  "choices.event.BALANCE_LOW": "Salio langu la ada ni dogo",
  "choices.sms.to": "SMS inaenda kwa {phone}.",
  "choices.sms.none": "Hatuna namba yako ya simu, kwa hivyo hatuwezi kutuma SMS.",
  "choices.email.to": "Barua pepe inaenda kwa {email}.",
  "choices.email.none":
    "Hatuna barua pepe yako, kwa hivyo hatuwezi kutuma. Weka moja kwenye Akaunti yangu.",
  "choices.account": "Badilisha hizi kwenye Akaunti yangu",
  "choices.claimedOff":
    "Mnunuzi anasubiri jibu lako kifurushi kikiwa mbele yake. Bila SMS huenda ukaona umechelewa.",
  "choices.offline": "Unahitaji mtandao ili kubadilisha hizi.",
  "choices.saved": "Chaguo zako zimehifadhiwa.",
  "choices.clash.title": "Ulibadilisha hii kwenye kifaa kingine",
  "choices.clash.body":
    "Ilihifadhiwa saa {time}. Ulichochagua hapa bado kipo, na bado hakijahifadhiwa.",
};
