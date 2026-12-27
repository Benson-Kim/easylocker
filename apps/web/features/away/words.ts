import type { Language } from "../../lib/i18n/translate";

/** Kept apart, because these are read by a worker and not by any page. */
export const awayWords = {
  en: {
    title: "We could not open this page",
    body: "Check your network, then try again.",
    ours: "If other sites open, the fault is ours. Wait a few minutes and try again.",
    again: "Try again",
  },
  sw: {
    title: "Hatukuweza kufungua ukurasa huu",
    body: "Angalia mtandao wako, kisha jaribu tena.",
    ours: "Ikiwa tovuti nyingine zinafunguka, tatizo ni letu. Subiri dakika chache kisha ujaribu tena.",
    again: "Jaribu tena",
  },
} as const satisfies Record<Language, Record<"title" | "body" | "ours" | "again", string>>;
