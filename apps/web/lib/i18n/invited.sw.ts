import type { invitedEn } from "./invited.en";

/** Drafts. Every line waits for a Swahili speaker. */
export const invitedSw: Record<keyof typeof invitedEn, string> = {
  "invited.as": "Umealikwa kufanya kazi hapa kama: {role}",
  "invited.staff": "Kama hukutarajia hili, kataa na umwambie unayemjua hapo.",
  "invited.accept": "Kubali",
  "invited.decline": "Kataa",
  "invited.accepted.title": "Umekubali. Imebaki hatua moja",
  "invited.accepted.body":
    "Ingia mara moja zaidi kwa barua pepe, nenosiri na msimbo tunaokutumia. Hapo ndipo kazi yako itaonekana.",
  "invited.signInAgain": "Ingia tena",
  "invited.password.title": "Weka barua pepe na nenosiri lako",
  "invited.password.body":
    "Utatolewa baada ya hili. Ingia kwa barua pepe na nenosiri jipya, kisha ukubali.",
  "invited.password.new": "Nenosiri jipya",
  "invited.password.hint": "Angalau herufi 12. Maneno manne yasiyohusiana ni rahisi kukumbuka.",
  "invited.password.again": "Nenosiri jipya tena",
  "invited.password.length": "Tumia herufi 12 hadi 128.",
  "invited.password.same": "Tumia herufi tofauti zaidi.",
  "invited.password.email": "Usiweke jina la barua pepe kwenye nenosiri.",
  "invited.password.differs": "Hizo mbili hazifanani.",
  "invited.password.save": "Hifadhi na utoke",
  "invited.email.problem": "Andika barua pepe kamili.",
  "invited.refused.password_needed.title": "Weka nenosiri kwanza",
  "invited.refused.password_needed.body":
    "Kazi hii inahitaji barua pepe na nenosiri pamoja na msimbo.",
  "invited.refused.leave_other_organisations_first.title": "Bado uko kwenye biashara",
  "invited.refused.leave_other_organisations_first.body":
    "Hakuna anayefanya kazi kwetu na kwenye biashara. Biashara yako ikuondoe kwanza.",
  "invited.refused.staff_stay_outside.title": "Tayari unafanya kazi kwetu",
  "invited.refused.staff_stay_outside.body":
    "Hakuna anayefanya kazi kwetu na kwenye biashara. Msimamizi mkuu lazima amalize jukumu lako kwetu kwanza.",
  "invited.refused.invitation_ended.title": "Mwaliko huu umeisha",
  "invited.refused.invitation_ended.body":
    "Muda mwingi umepita, au mmoja wa waliokubali ameondoka. Mwombe aliyekualika mwaliko mpya.",
};
