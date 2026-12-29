import type { peopleEn } from "./people.en";

/** Drafts. Every line waits for a Swahili speaker. */
export const peopleSw: Record<keyof typeof peopleEn, string> = {
  "people.you": "{name} (wewe)",
  "people.unnamed": "Hakuna jina kwenye rekodi",
  "people.tag.active": "Anaweza kuingia",
  "people.tag.invited": "Bado hajakubali",
  "people.oneAdmin.title": "Kuna msimamizi mkuu mmoja tu",
  "people.oneAdmin.yours":
    "Ukipoteza simu au nenosiri lako, hakuna anayeweza kumruhusu mtu kuingia. Msimamizi mkuu wa pili unayemwamini anahitajika leo.",
  "people.oneAdmin.theirs":
    "Akipoteza simu au nenosiri lake, hakuna anayeweza kumruhusu mtu kuingia. Msimamizi mkuu wa pili anahitajika leo.",
  "people.both.title.one": "Mtu {count} anafanya kazi kwetu na kwenye biashara",
  "people.both.title.other": "Watu {count} wanafanya kazi kwetu na kwenye biashara",
  "people.both.body":
    "Wanaweza kuamua kuhusu vifurushi na pesa zao wenyewe. Fungua kila mmoja na umalize moja kati ya hizo mbili.",
  "person.name": "Mtu huyu",
  "person.phone": "Simu",
  "person.noPhone": "Hakuna kwenye rekodi",
  "person.role.waits": "Lazima akubali kabla ya kuweza kufanya haya.",
  "person.role.unknown": "Ukurasa huu haujui jukumu hili linaruhusu nini.",
  "person.ownAlone":
    "Huyu ni wewe, na wewe ndiye msimamizi mkuu pekee. Lazima mwingine awe msimamizi mkuu kabla jukumu lako kuisha.",
  "person.lastAdmin":
    "Huyu ndiye msimamizi mkuu pekee, kwa hiyo jukumu haliwezi kuisha. Lazima mwingine awe msimamizi mkuu kwanza.",
  "person.readOnly": "Unaweza kusoma hii. Wasimamizi wakuu ndio wanaobadilisha.",
  "person.both.title": "Yuko pia kwenye biashara",
  "person.both.body":
    "Hakuna anayeruhusiwa kufanya kazi kwetu na kwenye biashara. Hii ilianza kabla ya sheria hiyo, na moja lazima iishe.",
  "person.both.leaves": "Akibaki kwenye biashara: mwondolee jukumu lake kwetu hapa chini.",
  "person.both.as": "{business}, kama {roles}",
  "person.remove": "Mwondoe kwa watu wetu",
  "person.withdraw": "Ondoa mwaliko",
  "person.takeRole": "Ondoa jukumu hili",
  "person.remove.title": "Umwondoe {name}?",
  "person.withdraw.title": "Uondoe mwaliko wa {name}?",
  "person.takeRole.title": "Umwondolee {name} jukumu la “{role}”?",
  "person.takeRole.change":
    "Anatolewa kila mahali ndani ya muda mfupi. Akiingia tena anaweza kufanya kazi kama: {roles}.",
  "person.withdraw.change": "Hawezi tena kuukubali.",
  "person.remove.stay": "Alichofanya, pamoja na jina lake.",
  "person.takeRole.stay": "Bado anafanya kazi kwetu. Kumzuia kabisa, ondoa kila jukumu.",
  "person.withdraw.stay": "Anaweza kualikwa tena.",
  "person.remove.oneLeft":
    "Kisha anabaki msimamizi mkuu mmoja tu. Akipoteza simu, hakuna anayeweza kumruhusu mtu kuingia.",
  "person.remove.back": "Usibadilishe chochote",
  "person.remove.why": "Kwa nini?",
  "person.remove.done.title": "{name} ameondolewa",
  "person.remove.done.body":
    "Hawezi tena kuingia. Iambie timu, na uchukue vitu vyetu alivyo navyo.",
  "person.takeRole.done.title": "Jukumu limeondolewa",
  "person.takeRole.done.body": "Ukurasa sasa unaonyesha kilichobaki.",
  "person.withdraw.done.title": "Mwaliko umeondolewa",
  "person.withdraw.done.body": "Haufungui chochote tena.",
  "person.may.system_admin.2": "Anabadilisha mipangilio, bei na mahali",
  "person.may.operations.1": "Anafungua, kubadilisha na kufunga mahali",
  "person.may.operations.2": "Anawaruhusu wauzaji, na kuwasimamisha",
  "person.may.operations.3": "Anatengeneza misimbo mipya, na kujibu maombi ya wenzake",
  "person.may.operations.4": "Anabadilisha mipangilio na bei",
  "person.may.support.1": "Anatafuta kifurushi chochote na kusoma historia yake",
  "person.may.support.2": "Anaamua ni rekodi ipi inahesabiwa mbili zikitofautiana",
  "person.may.support.3": "Anatengeneza misimbo mipya, na kujibu maombi ya wenzake",
  "person.may.support.4": "Anasimamisha vifaa na kuvifunga",
  "person.may.finance.1": "Anasoma malipo, marejesho ya pesa, ankara na madai",
  "person.may.maintenance.1": "Anaripoti hitilafu za mahali, na kuziondoa",
  "staff.refused.last_administrator.title": "Huyu ndiye msimamizi mkuu wa mwisho",
  "staff.refused.last_administrator.body":
    "Hakuna kilichobadilika. Lazima mwingine awe msimamizi mkuu kwanza.",
  "people.title": "Watu na majukumu",
  "people.both.unread": "Hatukuweza kuangalia ni nani aliye pia kwenye biashara.",
  "people.intro":
    "Kila mtu anayefanya kazi kwetu, na anachoruhusiwa kufanya. Waendeshaji hawamo kwenye orodha hii.",
  "people.toldApart": "{name}, simu inaishia {digits}",
  "people.add": "Ongeza mtu",
  "people.add.intro":
    "Mwenzako mpya anahitaji watu wawili: wewe unaomba, na mwingine anakubali. Hapo ndipo anapata mwaliko.",
  "people.find": "Jina, au angalau tarakimu 4 za nambari ya simu",
  "people.find.short": "Andika angalau herufi 2, au tarakimu 4.",
  "people.role": "Jukumu",
  "people.role.every": "Kila jukumu",
  "people.view": "Watu gani",
  "people.view.here": "Wako hapa au wamealikwa",
  "people.view.invited": "Wamealikwa",
  "people.view.left": "Wameondoka",
  "people.none.title": "Hakuna mtu hapa",
  "people.none.search":
    "Hakuna mtu katika kundi hili mwenye jina au nambari hii. Walioondoka wako chini ya Wameondoka.",
  "people.none.view": "Hakuna mtu katika kundi hili.",
  "people.noRole": "Hakuna tena",
  "people.column.who": "Jina",
  "people.column.roles": "Anafanya kazi kama",
  "people.column.seen": "Aliingia mwisho",
  "people.column.now": "Sasa",
  "people.tag.business": "Yuko pia kwenye biashara",
  "people.tag.bothRoles": "Msimamizi mkuu na uendeshaji",
  "people.tag.emergency": "Aliwekwa kwa dharura",
  "people.tag.left": "Ameondoka",
  "people.emergency.title": "Msimamizi mkuu aliwekwa kwa dharura",
  "people.emergency.body":
    "Mtu alifanya hili kwenye seva, na hakuna mwingine aliyekubali. Mtu huyo amewekwa alama kwenye orodha hii. Hakikisha unajua nani alifanya hivyo na kwa nini.",
  "people.around.unread":
    "Hatukuweza kuangalia kila kitu kuhusu timu. Huenda onyo halionekani hapa.",
  "person.left": "Mtu huyu hafanyi kazi kwetu tena. Alichofanya kinabaki kwenye rekodi.",
  "person.own": "Huyu ni wewe. Hakuna anayejiondolea jukumu lake: mwombe msimamizi mkuu mwingine.",
  "person.ownRole":
    "Huyu ni wewe. Hakuna anayejipa jukumu, hata mwingine akikubali. Msimamizi mkuu mwingine anaweza kukuombea.",
  "person.changeRole": "Badilisha jukumu hili",
  "person.giveMore": "Mpe jukumu moja zaidi",
  "person.giveAgain": "Mpe jukumu tena",
  "person.bothRoles.title": "Msimamizi mkuu na uendeshaji kwa mtu mmoja",
  "person.bothRoles.body":
    "Anayetoa majukumu hapaswi pia kufungua mahali na kuwaruhusu wauzaji. Ilianza kabla ya sheria hiyo. Ondoa moja kati ya hizo mbili.",
  "person.both.stays": "Akibaki kwetu: msimamizi wa biashara anamwondoa huko.",
  "person.both.only":
    "Akibaki kwetu: yeye ndiye msimamizi pekee huko, kwa hiyo mwingine lazima awe msimamizi kwanza.",
  "person.both.none":
    "Akibaki kwetu: biashara haina msimamizi, kwa hiyo uendeshaji wetu unamwondoa huko.",
  "person.alone.title": "Hakuna mwingine aliyekubali jukumu hili",
  "person.alone.body":
    "Msimamizi mkuu wa kwanza alilitoa peke yake, kwa sababu hakukuwa na mwingine bado. Inawezekana mara moja tu.",
  "person.emergency.title": "Aliwekwa msimamizi mkuu kwa dharura",
  "person.emergency.body":
    "Mtu alifanya hili kwenye seva, na hakuna mwingine aliyekubali. Kama hakuna anayeweza kueleza kwa nini, ondoa jukumu sasa.",
  "person.unagreed.look": "Soma nani na kwa nini",
  "person.waiting.title": "{who} aliomba jukumu hili: {role}",
  "person.waiting.body":
    "Linamsubiri mwingine akubali. Hadi hapo hakuna anayeweza kuomba jukumu lingine kwa mtu huyu.",
  "person.waiting.look": "Angalia ombi",
  "person.waiting.unread": "Hatukuweza kuona kama jukumu limeshaombwa.",
  "person.remove.what": "Jukumu jipya linachukua nafasi ya: {role}",
  "person.remove.change":
    "Anatolewa kila mahali ndani ya muda mfupi, na simu anayofanyia kazi inasimamishwa.",
  "person.remove.asked":
    "Matatizo aliyochukua yanarudi kwa wengine. Alichoomba kinaweza kukataliwa tu, na alichoidhinisha ambacho hakijatumika hakihesabiwi.",
  "person.gained": "Ataweza sasa",
  "person.gained.nothing": "Hakuna jipya",
  "person.lost": "Hataweza tena",
  "person.lost.nothing": "Hakuna kinachoondolewa",
  "person.history": "Kilichotokea kwa majukumu yake",
  "person.history.none": "Hakuna kwenye rekodi.",
  "person.history.unread": "Hatukuweza kusoma kilichotokea awali.",
  "person.history.more": "Hatua za zamani hazionyeshwi.",
  "person.step.by": "{when}, na {who}",
  "person.step.byServer": "mtu kwenye seva",
  "person.step.member.invited": "Alipewa jukumu: {role}",
  "person.step.member.invitation_accepted": "Alikubali: {role}",
  "person.step.member.invitation_declined": "Alikataa: {role}",
  "person.step.member.role_changed": "Jukumu lilibadilishwa kuwa: {role}",
  "person.step.member.removed": "Jukumu liliondolewa: {role}",
  "person.step.organisation_member.seeded": "Aliwekwa kama wa kwanza: {role}",
  "person.step.changed": "Kuna kilichobadilika: {role}",
  "person.may.system_admin.1": "Anaongeza watu wetu pamoja na mtu wa pili, na kuwaondoa",
  "person.may.system_admin.3": "Anakubali mwenzake akiomba jukumu au mpangilio",
  "person.may.operations.5": "Anakubali mwenzake akiomba jukumu au mpangilio",
  "ask.title": "Mpe {name} jukumu",
  "ask.who": "Nani?",
  "ask.name": "Jina kamili",
  "ask.name.hint": "Kama kwenye kitambulisho, ili mtu wa pili ajue ni nani.",
  "ask.name.problem": "Andika jina.",
  "ask.phone": "Nambari ya simu",
  "ask.phone.hint":
    "Yake mwenyewe, ambayo hakuna mwingine anaitumia. Kila msimbo wa kuingia unatumwa huko. Ichukue kutoka kwake, si kutoka kwenye ujumbe.",
  "ask.phone.problem": "Andika nambari kamili ya simu, kama 0712 345 678.",
  "ask.role": "Jukumu gani?",
  "ask.role.instead": "Jukumu gani badala yake?",
  "ask.role.legend": "Jukumu moja. Dogo zaidi linalotosha kwa kazi",
  "ask.roleGone": "Jukumu hili limebadilika au limeisha. Rudi na uangalie tena.",
  "ask.off.apart": "{role} haiwezekani: mtu mmoja hawezi kuwa msimamizi mkuu na uendeshaji.",
  "ask.off.cannotAgree": "{role} ni baadaye: mwenzako wa kwanza lazima aweze kukubali wanaofuata.",
  "ask.why": "Kwa nini, na nani anakubali",
  "ask.reason": "Kwa nini? Mtu wa pili anasoma hili",
  "ask.reason.alone": "Kwa nini? Inabaki kwenye rekodi",
  "ask.second.some": "Yeyote kati ya hawa anaweza kukubali: {names}.",
  "ask.second.only":
    "{names} pekee ndiye anayeweza kukubali sasa. Kama hayupo, hili linasubiri. Hakuna njia nyingine.",
  "ask.second.nobody":
    "Hakuna mwingine anayeweza kukubali sasa, kwa hiyo hili litasubiri. Kama haliwezi kusubiri, anayeendesha mfumo anaweza kuweka msimamizi mkuu kwa dharura.",
  "ask.second.unread":
    "Hatukuweza kuona nani anaweza kukubali. Lazima awe msimamizi mkuu mwingine, au mtu wa uendeshaji.",
  "ask.confirm.title": "Umwombee {name} jukumu hili: {role}?",
  "ask.change.new":
    "Mwenzako akikubali, anaalikwa. Anaingia kwa nambari hii ya simu, anakubali, na anaweka nenosiri.",
  "ask.change.more": "Mwenzako akikubali, anaweza pia kufanya kazi kama: {role}.",
  "ask.change.instead":
    "Mwenzako akikubali, anafanya kazi kama: {role}. Hapo anatolewa kila mahali, na kazi ambayo haijahifadhiwa inapotea.",
  "ask.stay": "Hakuna kinachobadilika hadi mwenzako akubali.",
  "ask.told": "Hakuna anayepata ujumbe. Mwambie mwenzako kuwa hili linasubiri kwenye Idhini.",
  "ask.alone.title": "Wewe ni wa kwanza, kwa hiyo unaweza kuongeza mtu mmoja peke yako",
  "ask.alone.body":
    "Inawezekana mara moja. Baadaye watu wawili wanakubali kila mwenzako mpya. Chagua mtu unayemjua vizuri.",
  "ask.alone.confirm.title": "Umwongeze {name} peke yako: {role}?",
  "ask.alone.confirm": "Ongeza mtu huyu",
  "ask.alone.change":
    "{name} anaalikwa sasa. Anaingia kwa nambari hii ya simu, anakubali, na anaweka nenosiri.",
  "ask.alone.stay": "Inabaki kwenye rekodi kuwa hakuna mwingine aliyekubali.",
  "ask.alone.told":
    "Hapati ujumbe, kwa hiyo mwambie. Mwenzako anayefuata anayeweza kukubali anaonyeshwa kuwa ulifanya hili peke yako.",
  "staff.refused.not_for_yourself.title": "Hili linakuhusu wewe",
  "staff.refused.not_for_yourself.body":
    "Hakuna anayeamua kuhusu jukumu lake mwenyewe. Mwenzako mwingine lazima ajibu.",
  "staff.refused.roles_kept_apart.title": "Majukumu haya mawili hayaendi pamoja",
  "staff.refused.roles_kept_apart.body":
    "Mtu mmoja hawezi kuwa msimamizi mkuu na uendeshaji. Hakuna kilichobadilika. Ondoa moja kwanza, au chagua mwingine.",
  "staff.refused.approver_first.title": "Anza na mtu anayeweza kukubali",
  "staff.refused.approver_first.body":
    "Mwenzako wa kwanza lazima awe msimamizi mkuu au uendeshaji, ili watu wawili waweze kukubali anayefuata.",
  "staff.refused.staff_already_requested.title": "Jukumu limeshaombwa",
  "staff.refused.staff_already_requested.body":
    "Ombi la mtu huyu bado linasubiri. Lijibu kwanza kwenye Idhini.",
  "staff.refused.password_needed.title": "Anahitaji nenosiri kwanza",
  "staff.refused.password_needed.body":
    "Hakuna kilichobadilika. Mwenye jukumu kwetu anaingia kwa nenosiri na msimbo. Mwombe aweke nenosiri.",
  "staff.refused.leave_other_organisations_first.title": "Bado yuko kwenye biashara",
  "staff.refused.leave_other_organisations_first.body":
    "Hakuna kilichobadilika. Hakuna anayefanya kazi kwetu na kwenye biashara. Lazima aondoke kwenye biashara kwanza.",
  "approvals.group.people": "Watu",
  "approvals.about.give_role": "Kumpa mtu jukumu",
  "approvals.about.give_named": "{name}: {role}",
  "approvals.view.alone": "Walioongezwa na mmoja",
  "approvals.view.emergency": "Kwa dharura",
  "approvals.tag.alone": "Hakuna mwingine aliyekubali",
  "approvals.tag.emergency": "Dharura, hakuna aliyekubali",
  "approval.approve.title.give_role": "Ukubali jukumu hili?",
  "approval.approve.change.give_role": "Anapata jukumu.",
  "approval.approve.stay.give_role": "Majina yenu wawili yanabaki kwenye rekodi kando ya jukumu.",
  "approval.off.unagreed": "Hii ni rekodi tu. Jukumu lilitolewa bila mtu wa pili.",
  "approval.off.aboutYou": "Hili linahusu jukumu lako mwenyewe, kwa hiyo mwingine lazima ajibu.",
  "approval.role.who": "Nani analipata",
  "approval.role.now": "Anafanya kazi kwetu sasa kama",
  "approval.role.now.none": "Bado hafanyi kazi kwetu",
  "approval.role.next": "Iliyoombwa",
  "approval.role.check":
    "Unamjua mtu huyu? Mpigie kwa nambari uliyokuwa nayo awali, si iliyo hapa. Kubali tu akisema ni sahihi.",
  "approval.role.invited":
    "Anaalikwa, na hapati ujumbe. Mwambie aingie kwa nambari hii ya simu, akubali, na aweke nenosiri.",
  "approval.role.at_once":
    "Anapata jukumu mara moja. Kama linachukua nafasi ya lingine, anatolewa kila mahali.",
  "approval.byServer": "Mtu kwenye seva",
  "approval.role.unclear":
    "Jukumu jipya linachukua nafasi ya moja kati ya haya, na ombi halisemi ni lipi. Muulize anayeomba.",
  "person.mayNot.system_admin": "Haoni vifurushi",
  "person.mayNot.finance": "Habadilishi chochote",
  "person.mayNot.maintenance": "Haoni vifurushi",
  "notices.title": "Mambo ya kujua kuhusu wenzako",
  "notices.intro":
    "Kila moja linahitaji mtu mmoja wa kulichunguza, ambaye hakushiriki. Hakuna anayeonyeshwa linalomhusu yeye mwenyewe.",
  "notices.view": "Yapi",
  "notices.view.waiting": "Hakuna aliyeangalia bado",
  "notices.view.seen": "Yaliyochunguzwa",
  "notices.none.title": "Hakuna kitu hapa",
  "notices.none.waiting": "Hakuna linalosubiri mtu alichunguze.",
  "notices.none.seen": "Hakuna aliyechunguza chochote bado.",
  "notice.do": "Cha kufanya",
  "notice.person": "Fungua {name}",
  "notice.see": "Nimelichunguza",
  "notice.see.title": "Umelichunguza hili?",
  "notice.see.change": "Linaondoka kwa kila mtu, na jina lako linabaki kando yake.",
  "notice.see.stay": "Hakuna anayepoteza jukumu wala kuingia kwa hili.",
  "notice.see.back": "Bado",
  "notice.see.done.title": "Limewekwa pembeni",
  "notice.see.done.body": "Liko chini ya Yaliyochunguzwa, na jina lako.",
  "notice.seenBy": "{who} alilichunguza, {when}",
  "notice.emergency_admin.title": "{name} aliwekwa msimamizi mkuu kwa dharura",
  "notice.emergency_admin.what":
    "Mtu alifanya hili kwenye seva yenyewe. Hakuna mtu wa pili aliyekubali, na haisemi nani alifanya.",
  "notice.emergency_admin.do":
    "Soma sababu, na umpigie anayeendesha seva. Kama hakuna anayeweza kueleza kwa nini ilihitajika, mwondolee {name} jukumu sasa, na nenosiri za seva zibadilishwe.",
  "notice.first_colleague.title": "{name} aliongeza mwenzake wa kwanza peke yake",
  "notice.first_colleague.what":
    "Inawezekana mara moja, kwa sababu hakukuwa na mwingine wa kukubali. Kuanzia sasa watu wawili wanakubali kila mtu.",
  "notice.first_colleague.do":
    "Kama mwenzake ni wewe, hakikisha jina na nambari ni zako. La sivyo hakikisha unamjua mtu huyo.",
  "notice.many_parcels.title": "{name} aliona wapokeaji wengi sana kwa saa moja",
  "notice.many_parcels.what":
    "Kila jina kwenye orodha, kila kifurushi kilichofunguliwa na kila nambari iliyoangaliwa inahesabiwa. Hiyo ni zaidi ya kazi inavyohitaji kawaida.",
  "notice.many_parcels.do":
    "Muulize {name} ilikuwa ya nini. Siku yenye simu nyingi ni sababu nzuri. Kama hakuna, au {name} hakuwa kazini wakati huo, ondoa jukumu: hilo linamtoa kila mahali.",
  "notice.unknown.title": "Jambo kuhusu {name}",
  "notice.unknown.what": "Ukurasa huu haujui aina hii bado.",
  "notice.unknown.do": "Mfungue mtu huyo na uangalie kilichotokea kwa majukumu yake.",
  "staff.refused.about_yourself.title": "Ulishiriki katika hili",
  "staff.refused.about_yourself.body": "Mtu ambaye hakushiriki lazima alichunguze.",
  "staff.refused.already_seen.title": "Mwenzako ameshalichunguza",
  "staff.refused.already_seen.body": "Liko chini ya Yaliyochunguzwa, na jina lake.",
  "person.step.member.joined": "Alipewa jukumu kwenye seva: {role}",
  "notice.many_parcels_in_a_day.title": "{name} aliona wapokeaji wengi sana kwa siku moja",
  "notice.many_parcels_in_a_day.what":
    "Huenda hawakuwa wengi kwa saa yoyote moja. Kwa saa 24 ni zaidi ya kazi inavyohitaji kawaida.",
  "notice.many_parcels_in_a_day.do":
    "Muulize {name} ilikuwa ya nini, na uangalie alifanyia kazi nini siku hiyo. Kama hakuna sababu nzuri, ondoa jukumu: hilo linamtoa kila mahali.",
  "notice.new_approver.title": "{name} anaweza kukubali mambo kuanzia sasa",
  "notice.new_approver.what":
    "Wenzako wawili walimpa jukumu la msimamizi mkuu au uendeshaji. Sasa anaweza kuwa mtu wa pili kwa majukumu na mipangilio.",
  "notice.new_approver.do":
    "Soma nani aliomba na nani alikubali. Kama hukutarajia hili, wapigie wote wawili, na umpigie {name} kwa nambari uliyokuwa nayo awali.",
  "notice.tookPart":
    "Ulishiriki katika hili, kwa hiyo mtu mwingine lazima alichunguze. Linabaki hapa hadi afanye hivyo.",
  "people.tag.ended": "Mwaliko umeisha",
  "person.role.until": "Anaweza kukubali hadi {when}.",
  "person.role.ended":
    "Hakuna aliyekubali kwa wakati, kwa hiyo haiwezi kukubaliwa tena. Omba jukumu tena kama bado linahitajika.",
  "approval.role.told":
    "Wengine wanaoweza kukubali wanapata ujumbe. Mtu mwenyewe hapati, kwa hiyo mwambie.",
};
