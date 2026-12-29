import type { callsEn } from "./calls.en";

/** Drafts. Awaiting a fluent reviewer. */
export const callsSw: Record<keyof typeof callsEn, string> = {
  "calls.first": "Wapigie hawa kwanza",
  "calls.first.body": "Wako pia kwenye orodha hapa chini.",
  "calls.by": "Piga simu kabla ya {when}",
  "calls.late": "Simu ilipaswa kupigwa kabla ya {when}",
  "calls.more": "Kuna wengine zaidi.",
  "calls.unread":
    "Hatukuweza kusoma ni simu zipi haziwezi kusubiri. Hii haimaanishi kwamba hakuna.",
  "calls.about.person": "Mtu",
  "calls.due": "Amua kabla ya {when}",
  "calls.whom": "Nani wa kupigia, kwa mpangilio huu",
  "calls.show": "Onyesha nambari",
  "calls.why": "Endelea kwa anayefuata hadi mtu awe na habari za mwendeshaji.",
  "calls.willBeRecorded": "Kuzionyesha kunarekodiwa kwa jina lako.",
  "calls.recorded": "Imerekodiwa: umeangalia nambari hizi.",
  "calls.failed": "Hatukuweza kupata nambari. Bonyeza tena kujaribu.",
  "calls.gone": "Mwendeshaji amepatikana, au mwenzako amelimaliza hili. Sasisha ukurasa.",
  "calls.who.RIDER": "Mwendeshaji",
  "calls.who.NAMED_PERSON": "Mtu waliyemtaja",
  "calls.who.CARRIER": "Wanayemfanyia kazi",
  "calls.who.EMERGENCY": "Huduma za dharura",
  "calls.noNumber": "Hakuna nambari kwenye rekodi. Endelea kwa anayefuata.",
  "calls.parcels": "Walicho nacho kwa rekodi yetu",
  "calls.parcels.show": "Orodhesha vifurushi vyao",
  "calls.parcels.count": "Kila kifurushi kwenye orodha kinahesabiwa kama ulichofungua.",
  "calls.parcels.none": "Hakuna kwa rekodi yetu.",
  "calls.parcels.more": "Kuna zaidi ya hivi.",
  "calls.parcels.failed": "Hatukuweza kupata orodha. Bonyeza tena kujaribu.",
};
