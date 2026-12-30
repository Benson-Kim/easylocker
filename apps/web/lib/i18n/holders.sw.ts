import type { holdersEn } from "./holders.en";

/** Drafts. Every line waits for a Swahili speaker. */
export const holdersSw: Record<keyof typeof holdersEn, string> = {
  "holder.open": "Kiko na mtu mwingine",
  "holder.title": "Andika nani anacho",
  "holder.intro":
    "Kwa wakati ambapo hakuna kifaa kinachoweza kusema tena: simu imepotea, rekodi haikufika, au lebo isiyo sahihi ilisomwa.",
  "holder.readOnly": "Huduma kwa wateja ndiyo huandika hili. Unaweza kusoma kifurushi.",
  "holder.ended":
    "Safari ya kifurushi hiki imeisha, kwa hiyo rekodi yake haiwezi kurekebishwa hapa. Mpokeaji au muuzaji akisema vingine, hilo ni lalamiko.",
  "holder.notThisWay": "Bidhaa tunazozitunza sisi hubadilisha mikono kwenye kituo kikuu, si hapa.",
  "holder.problem.title": "Rekodi kuhusu kifurushi hiki inasubiri uamuzi",
  "holder.problem.body":
    "Kama rekodi hiyo ni sahihi, ifanye ihesabiwe huko. Marekebisho ni ya wakati ambapo hakuna rekodi inayosema hivyo.",
  "holder.waiting.title": "Marekebisho ya kifurushi hiki tayari yanasubiri",
  "holder.waiting.body": "Mawili kwa pamoja yangepingana. Hayo yajibiwe, au yarudishwe, kwanza.",
  "holder.waiting.agreed":
    "Mwenzako alikubali, na bado hayajaingia kwenye rekodi. Yafungue ili kumaliza.",
  "holder.waiting.unread":
    "Hatukuweza kuona kama kuna marekebisho ya kifurushi hiki yanayosubiri. Angalia kwenye Idhini.",
  "holder.who": "Nani hasa anacho?",
  "holder.who.legend": "Kifurushi kiko na",
  "holder.kind.LOCATION": "Kituo",
  "holder.kind.LOCATION.help": "Duka, kituo kikuu au loka.",
  "holder.kind.RIDER": "Mwendeshaji",
  "holder.kind.RIDER.help": "Wetu, au wa msafirishaji.",
  "holder.kind.SELLER": "Muuzaji",
  "holder.kind.SELLER.help": "Kwa kifurushi kinachorudi tu. Kisha kinaisha kama kilichorudishwa.",
  "holder.seller.unknown":
    "Muuzaji hawezi kuchaguliwa hapa bado. Kama anacho kifurushi, akipokee kwa msimbo wake.",
  "holder.kind.RECIPIENT": "Mpokeaji",
  "holder.kind.RECIPIENT.help":
    "Kisha kinaisha kama kilichofikishwa, na hakuna anayeweza kutengua hilo hapa.",
  "holder.kind.problem": "Sema nani anacho.",
  "holder.place": "Kituo gani?",
  "holder.place.limited":
    "Hapa kuna vituo vinavyotajwa na rekodi za kifurushi hiki tu. Bado huwezi kuchagua kingine.",
  "holder.place.none":
    "Hakuna rekodi ya kifurushi hiki inayotaja kituo, na huruhusiwi kusoma orodha ya vituo.",
  "holder.rider": "Mwendeshaji yupi?",
  "holder.rider.own": "Wewe humo kwenye orodha hii. Mwenzako ndiye anaandika ulicho nacho.",
  "holder.rider.unread": "Hatukuweza kusoma nani anaendesha sasa. Jaribu tena.",
  "holder.rider.none": "Hakuna anayeendesha sasa.",
  "holder.choose": "Chagua",
  "holder.choose.problem": "Chagua mmoja kwenye orodha.",
  "holder.noMatch": "Hakuna chenye jina hili",
  "holder.buyer.asked": "Nilimpigia mpokeaji, na akasema anacho",
  "holder.buyer.asked.help": "Kwa nambari ya kifurushi hiki, si ile uliyopewa na mtu.",
  "holder.buyer.asked.problem": "Mpigie mpokeaji kwanza. Bila neno lake hili haliwezekani.",
  "holder.buyer.pay.title": "Malipo bado yako wazi",
  "holder.buyer.pay.body":
    "Rekodi haiwezi kusema kimefikishwa kabla muuzaji hajathibitisha malipo, au kuyaacha.",
  "holder.when": "Kilifika huko lini?",
  "holder.when.day": "Siku",
  "holder.when.time": "Saa",
  "holder.when.hint": "Kwa usahihi kadiri unavyojua, kwa saa za Nairobi.",
  "holder.when.missing": "Sema siku gani na saa ngapi.",
  "holder.when.future": "Huo ni wakati ujao.",
  "holder.when.early": "Huo ni wakati wa kabla kifurushi hakijaagizwa.",
  "holder.last.title": "Rekodi inasema kilibadilisha mikono baada ya hapo",
  "holder.last.body":
    "{from} alimpa {to}, {when}, na pande zote mbili zilirekodi. Kama saa yako si sahihi, ibadilishe hapo juu.",
  "holder.last.wrong": "Makabidhiano hayo ya mwisho yenyewe si sahihi",
  "holder.last.wrong.help": "Hayakutokea, au hayakuwa ya kifurushi hiki. Sema hapo chini unajuaje.",
  "holder.last.problem": "Sahihisha saa, au sema kwamba makabidhiano ya mwisho si sahihi.",
  "holder.proof": "Hili linategemea nini",
  "holder.how": "Unajuaje?",
  "holder.how.CALLED": "Nilimpigia aliye nacho",
  "holder.how.COUNTED": "Waliopo kituoni waliangalia rafu yao",
  "holder.how.PHOTO": "Nimeona picha ya lebo",
  "holder.how.PAPER": "Imeandikwa kwenye karatasi",
  "holder.how.problem": "Sema unajuaje.",
  "holder.evidence": "Uliona au kusikia nini, na kutoka kwa nani?",
  "holder.evidence.said": "{how}. {note}",
  "holder.ask.title": "Umwombe mwenzako akubali: {to} anacho?",
  "holder.ask.change": "Ombi linasubiri kwenye Idhini. Mwenzako wa huduma kwa wateja analijibu.",
  "holder.ask.then": "Akikubali, {to} anawajibika kwa kifurushi hiki, na {from} hawajibiki tena.",
  "holder.ask.last": "Linasema pia kwamba makabidhiano ya mwisho kwenye rekodi si sahihi.",
  "holder.ask.stay": "Hadi hapo rekodi inasema: {from}.",
  "holder.ask.safe": "Usiombe bado",
  "rider.open": "Mpe mwendeshaji",
  "rider.title": "Mpe mwendeshaji",
  "rider.intro":
    "Hutaja nani anakibeba kwenye sehemu inayofuata ya safari. Kama mtu alishatajwa, huyu anachukua nafasi yake.",
  "rider.readOnly": "Uendeshaji ndio huwapa waendeshaji vifurushi.",
  "rider.notNow": "Hakuna anayeweza kutajwa kwa kifurushi hiki sasa.",
  "rider.ask.title": "Umpe {name} kifurushi hiki?",
  "rider.ask.change": "{name} anatajwa kwa sehemu inayofuata ya safari.",
  "rider.ask.stay": "Kinabaki kilipo hadi akichukue, na simu yake au kituo kirekodi hilo.",
  "rider.ask.told": "Simu yake huchukua msimbo yenyewe. Hapati ujumbe, kwa hiyo mpigie.",
  "rider.ask.safe": "Bado",
  "rider.ask.confirm": "Mpe mwendeshaji huyu",
  "rider.done.title": "Mwendeshaji ametajwa",
  "rider.done.body": "Mpigie. Kifurushi husogea tu akikichukua.",
  "rider.back": "Rudi kwenye kifurushi",
  "sendBack.open": "Kirudishe kwa muuzaji",
  "sendBack.title": "Ukirudishe kwa muuzaji?",
  "sendBack.why": "Kwa nini kinarudi?",
  "sendBack.reason.SELLER_ASKED": "Muuzaji alikiomba",
  "sendBack.reason.SELLER_NOT_REACHED": "Muuzaji hapatikani",
  "sendBack.reason.PLACE_CLOSES": "Kituo kinafungwa",
  "sendBack.reason.NOT_DELIVERABLE": "Hakiwezi kufikishwa",
  "sendBack.change.buyer":
    "Mpokeaji hawezi kukichukua tena: msimbo wake unaacha kufanya kazi. Kama huenda bado anakitaka, mpigie kwanza, kwa sababu hakigeuki.",
  "sendBack.change.seller": "Muuzaji anapata msimbo, na anakipokea kwa msimbo huo tu.",
  "sendBack.change.paid":
    "Mpokeaji amelipa. Muuzaji anadaiwa pesa hizo, na hilo linabaki wazi hadi limalizwe.",
  "sendBack.stay": "Kinabaki kilipo hadi mwendeshaji au muuzaji akichukue.",
  "sendBack.told":
    "Muuzaji anapata msimbo wake kwa ujumbe. Mpokeaji hapati ujumbe, kwa hiyo mpigie.",
  "sendBack.safe": "Kiache kilipo",
  "sendBack.confirm": "Kirudishe",
  "sendBack.done.title": "Kinarudi kwa muuzaji",
  "sendBack.done.body": "Muuzaji anapata msimbo. Sasa lazima mtu akipeleke huko.",
  "sendBack.done.ask": "Waombe uendeshaji wampe mwendeshaji.",
  "sendBack.notYet":
    "Bado hakiwezi kurudi. Inawezekana mpokeaji akikikataa, majaribio yakiisha, muda wa kukichukua ukipita, au kituo kikiacha kupokea vifurushi.",
  "sendBack.waits":
    "Sasa kinamsubiri mpokeaji. Kinaweza kurudi muda wake wa kukichukua ukiisha, hata kituo kikifungwa.",
  "sendBack.planned": "Tayari kinarudi kwa muuzaji.",
  "staff.refused.holder_is_right.title": "Rekodi tayari inasema hivyo",
  "staff.refused.holder_is_right.body": "Hakuna kilichobadilika. Kifurushi kimerekodiwa huko sasa.",
  "staff.refused.holder_not_correctable.title": "Hili haliwezi kurekebishwa hapa",
  "staff.refused.holder_not_correctable.body":
    "Kifurushi sasa kiko na mtu ambaye hakiwezi kutoka kwake kwenda huko. Angalia historia yake.",
  "staff.refused.holder_not_found.title": "Mwendeshaji au kituo hiki hakipo tena",
  "staff.refused.holder_not_found.body":
    "Hakuna kilichobadilika. Fungua ukurasa tena na uchague upya.",
  "staff.refused.return_not_possible.title": "Bado hakiwezi kurudi",
  "staff.refused.return_not_possible.body":
    "Hakuna kilichobadilika. Ukurasa sasa unaonyesha hali ya kifurushi.",
  "staff.refused.return_already_planned.title": "Tayari kinarudi",
  "staff.refused.return_already_planned.body": "Mtu aliwahi. Hakuna kingine kinachohitajika.",
  "staff.refused.answer_awaited.title": "Muuzaji bado anaulizwa",
  "staff.refused.answer_awaited.body":
    "Mpokeaji anasema alilipa. Hadi muuzaji ajibu, au tuache kuuliza, kifurushi kinabaki kwa mpokeaji.",
  "staff.refused.return_not_priced.title": "Safari hii ya kurudi bado haina bei",
  "staff.refused.return_not_priced.body":
    "Hakuna kilichobadilika. Uendeshaji lazima waweke bei kwanza.",
  "staff.refused.no_leg_to_give.title": "Hakuna sehemu ya safari ya kutoa",
  "staff.refused.no_leg_to_give.body":
    "Mwendeshaji tayari yuko nacho, au hakuna kilichobaki cha kubeba. Angalia historia yake.",
  "staff.refused.rider_not_found.title": "Mtu huyu haendeshi tena",
  "staff.refused.rider_not_found.body": "Hakuna kilichobadilika. Chagua mwingine.",
  "rider.own": "Wewe humo kwenye orodha hii. Mwenzako ndiye anakutaja.",
  "rider.noPhone.problem": "Mwendeshaji huyu hawezi kutumwa sasa. Chagua mwingine.",
  "staff.refused.rider_has_no_phone.title": "Mwendeshaji huyu hawezi kutumwa sasa",
  "staff.refused.rider_has_no_phone.body":
    "Hana simu inayotumika inayoweza kuonyesha msimbo, kwa hiyo hakuna anayeweza kumpa kifurushi. Hakuna kilichobadilika. Chagua mwingine.",
  "staff.refused.before_the_booking.title": "Kifurushi hakikuwa kimesajiliwa wakati huo",
  "staff.refused.before_the_booking.body": "Hakuna kilichoandikwa. Sahihisha saa.",
  "staff.refused.before_the_last_handoff.title": "Kilibadilisha mikono baada ya hapo",
  "staff.refused.before_the_last_handoff.body":
    "Pande zote mbili zilirekodi. Hakuna kilichoandikwa. Sahihisha saa, au onyesha ukurasa upya na useme kwamba makabidhiano ya mwisho si sahihi.",
  "rider.noPhone.title": "Hatujui simu ya mwendeshaji huyu inayofanya kazi",
  "rider.noPhone.body":
    "Huenda imesimamishwa, au haikuwahi kuunganishwa hapa. Hapo haiwezi kuchukua msimbo, na hawezi kuchukua kifurushi. Chagua mwingine, au angalia Vifaa kwanza.",
  "holder.rider.noPhone":
    "Huenda imepotea au imesimamishwa. Kama kweli ana kifurushi, andika hivyo: rekodi inasema ukweli ulivyo. Hawezi kukipitisha kwa simu hiyo, kwa hiyo mpigie.",
};
