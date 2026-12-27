import type { Language } from "../../lib/i18n/translate";

export interface NoticeWords {
  title: string;
  draft: { title: string; body: string; missing: readonly string[] };
  parts: readonly { title: string; says: readonly string[] }[];
  otherLanguage: string;
}

/**
 * Every sentence has to be true of what is built today. What is not decided or not built is listed
 * as missing, and never filled in with a guess.
 */
export const noticeWords: Record<Language, NoticeWords> = {
  en: {
    title: "Your information and EasyLocker",
    draft: {
      title: "This is a draft",
      body: "A lawyer has not approved it yet. These things are still missing:",
      missing: [
        "Which licensed company carries the parcels",
        "In which country our computers are",
        "How long we keep each thing",
        "The number to call about your information",
      ],
    },
    parts: [
      {
        title: "If a parcel is coming to you",
        says: [
          "The seller gave us your name and phone number, and your email if they had it. For delivery to a door they also gave us the address.",
          "We use them to bring you the parcel, to send you its code, and to answer when something goes wrong.",
          "The seller, the shop, hub or rider who has your parcel, and our own support staff can see them.",
          "The label shows only what people call you, the last three digits of your phone number and where the parcel goes.",
        ],
      },
      {
        title: "If you send parcels with us",
        says: [
          "When you register you give us a name and a phone number, and a tax number, email and address where the form asks for them. We use them to check who you are and to reach you.",
          "Our staff and the people who manage your organisation here can see them. The tax number is shown only by its last characters.",
          "What you tell us about a buyer is seen by your team, and by whoever carries or keeps that parcel.",
        ],
      },
      {
        title: "On your own phone or computer",
        says: [
          "This site keeps your language there, and keeps you signed in if you have an account.",
          "For sellers it also keeps drafts of bookings, how you last signed in and the area you collect from. Signing out removes the drafts and the area.",
          "There is no advertising here, and no other company follows what you do on these pages.",
        ],
      },
      {
        title: "How long we keep it",
        says: [
          "Nothing about a parcel is deleted by itself today. We have not yet decided how long each thing is kept.",
        ],
      },
      {
        title: "What you can do",
        says: [
          "You can ask what we have about you, and ask us to correct it or to delete it.",
          "You can also complain to the Office of the Data Protection Commissioner, at odpc.go.ke.",
        ],
      },
    ],
    otherLanguage: "Kiswahili",
  },
  sw: {
    title: "Taarifa zako na EasyLocker",
    draft: {
      title: "Hii ni rasimu",
      body: "Mwanasheria bado hajaiidhinisha. Mambo haya bado hayapo:",
      missing: [
        "Kampuni yenye leseni inayosafirisha vifurushi",
        "Nchi ambayo kompyuta zetu zipo",
        "Muda tunaohifadhi kila kitu",
        "Namba ya kupiga kuhusu taarifa zako",
      ],
    },
    parts: [
      {
        title: "Ikiwa kifurushi kinakuja kwako",
        says: [
          "Muuzaji alitupa jina na namba yako ya simu, na barua pepe yako kama alikuwa nayo. Kwa kupelekewa mlangoni alitupa pia anwani.",
          "Tunazitumia kukuletea kifurushi, kukutumia msimbo wake, na kujibu jambo likienda vibaya.",
          "Muuzaji, duka, kituo au mwendeshaji aliye na kifurushi chako, na watu wetu wa huduma wanaweza kuziona.",
          "Lebo inaonyesha tu unavyoitwa, tarakimu tatu za mwisho za simu yako na kifurushi kinakokwenda.",
        ],
      },
      {
        title: "Ikiwa unatuma vifurushi nasi",
        says: [
          "Unapojisajili unatupa jina na namba ya simu, na namba ya kodi, barua pepe na anwani pale fomu inapoziomba. Tunazitumia kuthibitisha wewe ni nani na kukufikia.",
          "Wafanyakazi wetu na watu wanaosimamia shirika lako hapa wanaweza kuziona. Namba ya kodi inaonyeshwa kwa herufi zake za mwisho tu.",
          "Unachotuambia kuhusu mnunuzi kinaonwa na timu yako, na yeyote anayebeba au kuhifadhi kifurushi hicho.",
        ],
      },
      {
        title: "Kwenye simu au kompyuta yako",
        says: [
          "Tovuti hii huweka hapo lugha yako, na hukuacha ukiwa umeingia kama una akaunti.",
          "Kwa wauzaji huweka pia rasimu za oda, jinsi ulivyoingia mara ya mwisho na eneo tunakochukulia. Ukitoka, rasimu na eneo huondolewa.",
          "Hakuna matangazo hapa, na hakuna kampuni nyingine inayofuatilia unachofanya kwenye kurasa hizi.",
        ],
      },
      {
        title: "Tunazihifadhi kwa muda gani",
        says: [
          "Leo hakuna taarifa ya kifurushi inayofutwa yenyewe. Bado hatujaamua kila kitu kitahifadhiwa kwa muda gani.",
        ],
      },
      {
        title: "Unachoweza kufanya",
        says: [
          "Unaweza kuuliza tuna taarifa gani kukuhusu, na kutuomba tuzirekebishe au tuzifute.",
          "Unaweza pia kulalamika kwa Ofisi ya Kamishna wa Ulinzi wa Data, kwenye odpc.go.ke.",
        ],
      },
    ],
    otherLanguage: "English",
  },
};
