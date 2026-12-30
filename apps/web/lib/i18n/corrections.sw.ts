import type { correctionsEn } from "./corrections.en";

/** Drafts. Every line waits for a Swahili speaker. */
export const correctionsSw: Record<keyof typeof correctionsEn, string> = {
  "holder.named": "{name}, {detail}",
  "holder.unnamed": "Hakuna jina kwenye rekodi",
  "holder.toldApart": "{name}, simu inaishia {digits}",
  "holder.riderUnnamed": "Mwendeshaji tusiyeweza kumtaja",
  "holder.placeUnnamed": "Kituo tusichoweza kukitaja",
  "holder.now": "Kwa rekodi yetu sasa",
  "holder.after": "Baada ya marekebisho",
  "approvals.about.correct_holder": "Kurekebisha nani ana kifurushi",
  "approval.correct.before": "Kwa rekodi ya wakati huo",
  "approval.correct.happened": "Kilifika huko",
  "approval.correct.evidence": "Kilichoandikwa",
  "approval.correct.buyer": "Mpokeaji alipigiwa",
  "approval.correct.buyer.yes": "Ndiyo, na akasema anacho",
  "approval.correct.buyer.no": "Hapana",
  "approval.correct.check.title": "Uliza upande wa pili mwenyewe",
  "approval.correct.check.body":
    "Mpigie aliye nacho sasa, kwa nambari uliyokuwa nayo awali. Baada ya hili, {from} hawajibiki tena kwa kifurushi, kwa hiyo upotevu unaweza kufichwa kwa njia hii.",
  "approval.correct.last.title": "Hili ni la kabla ya makabidhiano ya mwisho kwenye rekodi",
  "approval.correct.last.body":
    "Mwenzako anasema makabidhiano ya mwisho yenyewe si sahihi. Pande zote mbili ziliyarekodi, kwa hiyo uliza zote kabla hujakubali.",
  "approval.correct.noPhone.title": "Hatujui simu ya mwendeshaji huyu inayofanya kazi",
  "approval.correct.noPhone.body":
    "Hawezi kukipitisha kifurushi wala kurekodi anachofanya nacho. Kama kweli anacho, kubali hata hivyo, na uhakikishe kwamba mtu anakichukua.",
  "approval.correct.lately.one":
    "Mwenzako huyu aliomba marekebisho {count} katika siku 30 zilizopita.",
  "approval.correct.lately.other":
    "Mwenzako huyu aliomba marekebisho {count} katika siku 30 zilizopita.",
  "approval.off.ownParcel":
    "Wewe ni mmoja wa pande mbili hapa, kwa hiyo mtu mwingine lazima ajibu.",
  "approval.off.supportOnly": "Huduma kwa wateja pekee ndiyo hujibu hili.",
  "approval.approve.title.correct_holder": "Hili liingie kwenye rekodi?",
  "approval.approve.change.correct_holder":
    "Rekodi inabadilika mara moja. {to} anawajibika kwa kifurushi kuanzia hapo.",
  "approval.correct.final.RECIPIENT":
    "Kifurushi kinahesabiwa kuwa kimefikishwa. Mpokeaji anaambiwa, na kwa muda anaweza kusema si kweli.",
  "approval.correct.final.SELLER":
    "Kifurushi kinaisha kama kilichorudishwa. Hakuna anayeweza kutengua hilo hapa.",
  "approval.approve.stay.correct_holder":
    "Kilichokuwepo awali kinabaki kwenye historia. Hili linawekewa alama ya kurekebishwa.",
  "approval.correct.told":
    "Muuzaji anaona hili kwenye kifurushi. Mpokeaji anapata ujumbe tu kama kinaweza kuchukuliwa sasa.",
  "approval.correct.done.title": "Limeingia kwenye rekodi",
  "approval.correct.done.body":
    "Historia ya kifurushi inalionyesha, likiwa na alama ya kurekebishwa baadaye.",
  "approval.correct.left": "Watu wawili walikubali, na rekodi bado haijabadilika.",
  "approval.correct.apply": "Liweke kwenye rekodi sasa",
  "approval.correct.open": "Fungua kifurushi",
  "staff.refused.correction_refused.title": "Mmekubali, lakini rekodi haikuweza kubadilika",
  "staff.refused.correction_refused.body":
    "Ama malipo bado yako wazi, au kifurushi kingeisha kama kilichorudishwa kabla ya mtu kukirudisha. Malizeni hilo kwanza. Makubaliano yanabaki, na huduma kwa wateja wanaweza kumalizia hapa.",
  "staff.refused.correction_moved.title": "Kifurushi kimebadilisha mikono tangu hapo",
  "staff.refused.correction_moved.body":
    "Mtu alikipitisha baada ya hili kuandikwa, na labda kilirudi. Hakuna kilichobadilika. Angalia historia yake, na uandike marekebisho mapya kama bado si sahihi.",
  "staff.refused.already_corrected.title": "Hili tayari liko kwenye rekodi",
  "staff.refused.already_corrected.body": "Mwenzako aliwahi. Ukurasa sasa unalionyesha.",
};
